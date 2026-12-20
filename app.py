
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
import os
import re

from multi_ai_service import get_ai_answers
from evaluation_service import evaluate_all_answers
from rubric import RUBRIC
from pdf_service import (
    extract_text_from_pdf,
    get_pdf_text_info,
    select_relevant_sections
)
from database import (
    init_db,
    save_evaluation,
    get_evaluation_history
)
from evidence_verifier import verify_claims


app = Flask(__name__)

# Initialize the existing database without deleting records.
init_db()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# --------------------------------------------------
# ANSWER COMPLETENESS VALIDATION
# --------------------------------------------------

MIN_ANSWER_CHARACTERS = 500

INCOMPLETE_ENDINGS = (
    " and", " or", " because", " such as", " including",
    " which", " that", " with", " to", " of", " for",
    " in", " by", " from", " are", " is", " has", " have",
    " can", " may", " through", " leading to",
    " resulting in", " compared with", " compared to",
    " approximately", " around", " about", " between"
)

PROVIDER_ERROR_PHRASES = (
    "rate limit exceeded",
    "invalid api key",
    "authentication failed",
    "internal server error",
    "unable to generate a response",
    "please try again later"
)


def check_answer_completeness(answer):
    """
    Basic heuristic checks for empty, short, or obviously
    truncated answers. This does not verify factual accuracy.
    """
    if isinstance(answer, dict):
        answer = answer.get("answer", "")

    text = str(answer or "").strip()

    if not text:
        return False, "The answer is empty."

    if len(text) < MIN_ANSWER_CHARACTERS:
        return False, (
            f"Answer is too short: {len(text)} characters."
        )

    lowered = text.lower()

    if any(
        phrase in lowered
        for phrase in PROVIDER_ERROR_PHRASES
    ):
        return False, "The answer appears to contain a provider error."

    final_text = re.sub(r"[\s*_`#]+$", "", text).strip()

    if not final_text:
        return False, "No readable answer was found."

    if final_text.endswith(("...", "…")):
        return False, "The answer ends with an ellipsis."

    if final_text.endswith((",", ":", ";", "-", "—")):
        return False, "The answer ends with unfinished punctuation."

    final_lower = final_text.lower()

    if final_lower.endswith(INCOMPLETE_ENDINGS):
        return False, "The answer may stop mid-sentence."

    # Flag a final numerical fragment such as "fell by 0.3".
    if re.search(r"\b\d+(?:\.\d+)?\s*%?$", final_text):
        return False, (
            "The answer may end with an unfinished numerical claim."
        )

    # Require several completed sentences for this research-answer task.
    sentence_count = len(
        re.findall(r"""[.!?](?:['"’”)]*)?(?=\s|$)""", text)
    )

    if sentence_count < 3:
        return False, (
            "The answer contains fewer than three completed sentences."
        )

    return True, "Passed basic completeness checks."


def validate_and_retry_answers(question, papers, initial_answers):
    """
    Keep valid answers. Retry incomplete ones using the existing
    multi-provider service, then recheck only the affected providers.
    """
    valid_answers = {}
    incomplete = {}

    for ai_name, answer in initial_answers.items():
        if isinstance(answer, dict):
            answer_text = answer.get("answer", "")
        else:
            answer_text = str(answer or "")

        is_complete, reason = check_answer_completeness(answer_text)

        if is_complete:
            valid_answers[ai_name] = answer_text
        else:
            incomplete[ai_name] = reason
            print(
                f"WARNING: {ai_name} failed completeness validation: "
                f"{reason}"
            )

    if not incomplete:
        return valid_answers, {}

    print("\nRetrying providers with incomplete answers...")

    retry_question = (
        question
        + "\n\nIMPORTANT: Provide a complete, self-contained answer. "
        "Address every part of the research question. Finish every "
        "sentence and do not stop halfway through a claim or statistic. "
        "Use the supplied research evidence and do not invent facts."
    )

    try:
        retry_answers = get_ai_answers(retry_question, papers)
    except Exception as exc:
        print("Retry request failed:", exc)
        return valid_answers, incomplete

    still_incomplete = {}

    for ai_name, original_reason in incomplete.items():
        retry_answer = retry_answers.get(ai_name)

        if retry_answer is None:
            still_incomplete[ai_name] = (
                "No answer was returned on retry. " + original_reason
            )
            continue

        if isinstance(retry_answer, dict):
            retry_text = retry_answer.get("answer", "")
        else:
            retry_text = str(retry_answer or "")

        is_complete, reason = check_answer_completeness(retry_text)

        if is_complete:
            valid_answers[ai_name] = retry_text
            print(
                f"{ai_name} passed completeness validation after retry."
            )
        else:
            still_incomplete[ai_name] = reason
            print(
                f"{ai_name} still failed validation: {reason}"
            )

    return valid_answers, still_incomplete


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():
    records = get_evaluation_history()
    total_records = len(records)

    question_count = len({
        record["question"] for record in records
    })

    grouped = {}

    for record in records:
        ai_name = record["ai_name"]
        grouped.setdefault(ai_name, []).append(
            float(record["percentage"])
        )

    performance = []

    for ai_name, scores in grouped.items():
        average = round(sum(scores) / len(scores), 2)

        performance.append({
            "name": ai_name,
            "count": len(scores),
            "average": average
        })

    performance.sort(
        key=lambda item: item["average"],
        reverse=True
    )

    overall_average = (
        round(
            sum(
                item["average"] * item["count"]
                for item in performance
            ) / total_records,
            2
        )
        if total_records else 0
    )

    return render_template(
        "dashboard.html",
        total_records=total_records,
        ai_count=len(grouped),
        question_count=question_count,
        overall_average=overall_average,
        performance=performance,
        ai_names=[
            item["name"] for item in performance
        ],
        ai_scores=[
            item["average"] for item in performance
        ]
    )


# --------------------------------------------------
# HISTORY
# --------------------------------------------------

@app.route("/history")
def history():
    records = get_evaluation_history()

    return render_template(
        "history.html",
        records=records
    )


# --------------------------------------------------
# MAIN PAGE AND EVALUATION
# --------------------------------------------------

@app.route("/", methods=["GET", "POST"])
def home():
    question = ""
    papers = ""
    uploaded_files = []
    answers = None
    evaluations = {}
    comparison = None
    preferred_ai = None
    error_message = None
    incomplete_answers = {}
    evidence_results = {}

    if request.method == "POST":
        try:
            print("\n================================")
            print("STARTING NEW EVALUATION")
            print("================================")

            # 1. Read the research question.
            question = request.form.get(
                "question", ""
            ).strip()

            if not question:
                raise ValueError(
                    "Please enter a research question."
                )

            # 2. Extract and select text from PDFs.
            pdf_files = request.files.getlist("papers")
            all_pdf_text = []

            for pdf_file in pdf_files:
                if not pdf_file or not pdf_file.filename:
                    continue

                filename = secure_filename(pdf_file.filename)

                if not filename.lower().endswith(".pdf"):
                    raise ValueError(
                        f"{filename} is not a PDF file."
                    )

                pdf_path = os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )

                pdf_file.save(pdf_path)
                uploaded_files.append(filename)

                print(f"\nReading PDF: {filename}")

                pdf_text = extract_text_from_pdf(pdf_path)

                if not pdf_text.strip():
                    print(
                        f"WARNING: No text extracted from {filename}"
                    )
                    continue

                text_info = get_pdf_text_info(pdf_text)
                print("Extracted text information:", text_info)

                if not text_info["has_substantial_text"]:
                    print(
                        "WARNING: This PDF contains fewer than "
                        "300 extracted words. Check its contents."
                    )

                relevant_text = select_relevant_sections(
                    pdf_text,
                    question,
                    max_chars=18000
                )

                print(
                    f"Selected {len(relevant_text)} characters "
                    f"from {filename}"
                )

                print(
                    "Selected text preview:",
                    " ".join(relevant_text.split())[:400]
                )

                all_pdf_text.append(
                    "\n\n===== RESEARCH PAPER: "
                    + filename
                    + " =====\n\n"
                    + relevant_text
                )

            papers = "\n".join(all_pdf_text)

            # 3. Add optional pasted research material.
            pasted_papers = request.form.get(
                "papers_text", ""
            ).strip()

            if pasted_papers:
                if papers.strip():
                    papers += (
                        "\n\n===== ADDITIONAL RESEARCH "
                        "EVIDENCE =====\n\n"
                        + pasted_papers
                    )
                else:
                    papers = pasted_papers

            # 4. Print diagnostics.
            print("\n--- CURRENT EVALUATION ---")
            print("Question:", question)
            print("Uploaded PDFs:", uploaded_files)
            print("Evidence characters:", len(papers))
            print("--- END DIAGNOSTICS ---\n")

            # 5. Generate AI answers.
            print("Generating AI answers...")

            initial_answers = get_ai_answers(
                question,
                papers
            )

            if not initial_answers:
                raise RuntimeError(
                    "No AI answers were returned."
                )

            print(
                f"Received answers from {len(initial_answers)} "
                "AI assistant(s)."
            )

            # 6. Validate completeness and retry where necessary.
            answers, incomplete_answers = validate_and_retry_answers(
                question,
                papers,
                initial_answers
            )

            for ai_name, answer in answers.items():
                print(f"\n--- {ai_name} ANSWER CHECK ---")
                print("Answer length:", len(answer))
                print(
                    "Answer preview:",
                    " ".join(answer.split())[:400]
                )
                print("--- END ANSWER CHECK ---")

            if incomplete_answers:
                print(
                    "\nWARNING: Answers excluded from scoring:"
                )
                for ai_name, reason in incomplete_answers.items():
                    print(f"  {ai_name}: {reason}")

            if not answers:
                raise RuntimeError(
                    "No AI provider returned an answer that passed "
                    "the completeness checks. Please try again."
                )

            # 7. Evaluate only validated answers.
            print("\nEvaluating AI answers...")

            evaluations = evaluate_all_answers(
                question,
                answers,
                papers
            )

            if not evaluations:
                raise RuntimeError(
                    "The evaluation service returned no results."
                )

            # Only retain evaluations for answers that will be displayed.
            evaluations = {
                ai_name: evaluation
                for ai_name, evaluation in evaluations.items()
                if ai_name in answers
            }

            if not evaluations:
                raise RuntimeError(
                    "No validated AI answers were evaluated."
                )

            print("Evaluations completed.")

            # 8. Verify candidate claims against research text.
            # This is keyword/numeric matching, not proof of truth.
            if papers.strip():
                for ai_name, answer in answers.items():
                    if isinstance(answer, dict):
                        answer = answer.get("answer", "")

                    claims = [
                        sentence.strip()
                        for sentence in re.split(
                            r"(?<=[.!?])\s+",
                            str(answer)
                        )
                        if len(sentence.strip()) >= 25
                    ]

                    evidence_results[ai_name] = verify_claims(
                        claims[:10],
                        papers,
                        top_k=3
                    )

                print("Evidence verification completed.")
            else:
                print(
                    "No research text supplied; "
                    "evidence verification was skipped."
                )

            # 9. Calculate scores and percentages.
            comparison = {}

            for ai_name, evaluation in evaluations.items():
                scores = {}
                reasons = {}

                for criterion, data in evaluation.items():
                    score = int(data["score"])

                    if not 1 <= score <= 5:
                        raise ValueError(
                            f"Invalid score for {ai_name}, "
                            f"{criterion}: {score}"
                        )

                    scores[criterion] = score
                    reasons[criterion] = data.get("reason", "")

                total = sum(scores.values())
                maximum = len(scores) * 5

                percentage = (
                    round((total / maximum) * 100, 2)
                    if maximum else 0
                )

                comparison[ai_name] = {
                    "scores": scores,
                    "reasons": reasons,
                    "total": total,
                    "maximum": maximum,
                    "percentage": percentage
                }

            # 10. Identify the highest-scoring evaluated assistant.
            if comparison:
                preferred_ai = max(
                    comparison,
                    key=lambda ai: comparison[ai]["percentage"]
                )

                print(
                    f"\nHighest-scoring AI: {preferred_ai} "
                    f"({comparison[preferred_ai]['percentage']}%)"
                )

            # 11. Save successfully evaluated answers.
            saved_count = 0

            for ai_name, evaluation in evaluations.items():
                scores_to_save = {
                    criterion: {
                        "score": int(data["score"]),
                        "reason": data.get("reason", "")
                    }
                    for criterion, data in evaluation.items()
                }

                answer = answers.get(ai_name, "")

                if isinstance(answer, dict):
                    answer = answer.get("answer", "")

                result = comparison[ai_name]

                save_evaluation(
                    question=question,
                    ai_name=ai_name,
                    answer=str(answer),
                    scores=scores_to_save,
                    total_score=result["total"],
                    percentage=result["percentage"]
                )

                saved_count += 1

            print(
                f"Saved {saved_count} evaluation record(s) "
                "to the database."
            )

            print("\n================================")
            print("EVALUATION COMPLETED")
            print("================================")

        except Exception as exc:
            error_message = str(exc)
            print("\nEVALUATION ERROR:", error_message)

    return render_template(
        "index.html",
        question=question,
        papers=papers,
        uploaded_files=uploaded_files,
        answers=answers,
        evaluations=evaluations,
        comparison=comparison,
        preferred_ai=preferred_ai,
        rubric=RUBRIC,
        error_message=error_message,
        incomplete_answers=incomplete_answers,
        evidence_results=evidence_results
    )


# --------------------------------------------------
# RUN FLASK
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)



