
from concurrent.futures import ThreadPoolExecutor, as_completed

from gemini_service import ask_gemini
from groq_service import ask_groq
from openrouter_service import ask_openrouter


MAX_TOTAL_PAPER_CHARACTERS = 60000
MAX_RETRIES = 1
MIN_ANSWER_CHARACTERS = 200

SHORT_ANSWER_INSTRUCTION = """
IMPORTANT RESPONSE REQUIREMENTS:
- Answer in approximately 150–200 words.
- Address each part of the research question.
- Use evidence from the supplied research material.
- Identify interventions, populations, comparisons, and outcomes
  when the evidence supports them.
- Compare sources or approaches where meaningful.
- Explain limitations and differences supported by the evidence.
- Support factual claims with specific details from the supplied text.
- Do not invent studies, results, statistics, page numbers, or references.
- Do not mention a paper unless it appears in the supplied material.
- Distinguish evidence reported by the paper from your own interpretation.
- If evidence is missing, explicitly state that limitation.
- Finish with a complete sentence and a clear conclusion.
"""

PAPER_MARKER = "===== RESEARCH PAPER:"


def split_paper_sections(papers):
    """Split labelled research material into individual paper sections."""
    if not papers or not papers.strip():
        return []

    sections = [
        section.strip()
        for section in papers.split(PAPER_MARKER)
        if section.strip()
    ]

    if not sections:
        return [papers.strip()]

    return [
        f"{PAPER_MARKER} {section}"
        for section in sections
    ]


def trim_section(section, character_limit):
    """Trim a long section while preserving its beginning and end."""
    if len(section) <= character_limit:
        return section

    if character_limit <= 0:
        return ""

    notice = "\n[Middle of this paper's extracted text omitted]\n"

    if character_limit <= len(notice):
        return section[:character_limit]

    available = character_limit - len(notice)
    start_size = available // 2
    end_size = available - start_size

    return (
        section[:start_size]
        + notice
        + section[-end_size:]
    )


def prepare_balanced_papers(papers):
    """Prepare labelled paper sections within the character budget."""
    sections = split_paper_sections(papers)

    if not sections:
        return ""

    section_limit = max(
        1,
        MAX_TOTAL_PAPER_CHARACTERS // len(sections)
    )

    selected_sections = [
        trim_section(section, section_limit)
        for section in sections
    ]

    result = "\n\n".join(
        section for section in selected_sections if section
    )

    if len(result) > MAX_TOTAL_PAPER_CHARACTERS:
        result = result[:MAX_TOTAL_PAPER_CHARACTERS].rstrip()

    return result


def validate_answer(answer):
    """
    Basic structural checks only.
    These checks cannot prove that an answer is factually correct.
    """
    if not answer or not isinstance(answer, str):
        return False, "The provider returned an empty answer."

    answer = answer.strip()

    if len(answer) < MIN_ANSWER_CHARACTERS:
        return False, (
            f"Answer is too short ({len(answer)} characters)."
        )

    lower_answer = answer.lower()

    invalid_outputs = [
        "user safety: safe",
        "i cannot generate a response",
        "an error occurred",
    ]

    if any(item in lower_answer for item in invalid_outputs):
        return False, "The provider returned an error or non-answer."

    # Check for obvious unfinished endings.
    unfinished_endings = (
        " and",
        " or",
        " because",
        " such as",
        " including",
        " therefore",
        " which",
        " that",
        " with",
        " to",
        " of",
        " for",
        " in",
        " by",
        " promoting",
    )

    if lower_answer.endswith(unfinished_endings):
        return False, "The answer appears to end mid-sentence."

    # A final word followed by a comma or colon often indicates
    # an unfinished list or sentence. Do not reject semicolons
    # automatically because they can be used in complete sentences.
    if answer.endswith((",", ":")):
        return False, "The answer appears to end with unfinished text."

    return True, "Answer passed basic completeness checks."


def generate_valid_answer(
    provider_name,
    provider_function,
    question,
    papers,
):
    """Generate an answer and retry once if basic checks fail."""
    last_error = None

    for attempt in range(MAX_RETRIES + 1):
        try:
            answer = provider_function(question, papers)
            answer = str(answer).strip() if answer else ""

            is_valid, message = validate_answer(answer)

            if is_valid:
                if attempt > 0:
                    print(
                        f"{provider_name} passed validation "
                        f"on retry {attempt}."
                    )

                return answer, None

            last_error = message
            print(
                f"{provider_name}: attempt {attempt + 1} "
                f"failed validation: {message}"
            )

        except Exception as exc:
            last_error = str(exc)
            print(
                f"{provider_name}: attempt {attempt + 1} "
                f"failed: {exc}"
            )

    return None, (
        f"Answer failed after {MAX_RETRIES + 1} attempt(s): "
        f"{last_error}"
    )


def get_ai_answers(question, papers=""):
    """Generate and validate research answers from three providers."""
    if not question or not question.strip():
        raise ValueError("Please enter a research question.")

    balanced_papers = prepare_balanced_papers(papers)

    print("\n--- PROVIDER INPUT CHECK ---")
    print("Question:", question.strip())
    print("Research text characters:", len(balanced_papers))

    if balanced_papers:
        print("Research paper labels found:")
        for line in balanced_papers.splitlines():
            if line.startswith(PAPER_MARKER):
                print(" ", line)
    else:
        print("No research-paper text supplied.")

    print("--- END PROVIDER INPUT CHECK ---\n")

    concise_question = (
        question.strip()
        + "\n\n"
        + SHORT_ANSWER_INSTRUCTION
    )

    providers = {
        "Gemini": ask_gemini,
        "Groq": ask_groq,
        "OpenRouter": ask_openrouter,
    }

    answers = {}
    errors = {}

    with ThreadPoolExecutor(
        max_workers=len(providers)
    ) as executor:
        future_to_name = {
            executor.submit(
                generate_valid_answer,
                name,
                function,
                concise_question,
                balanced_papers,
            ): name
            for name, function in providers.items()
        }

        for future in as_completed(future_to_name):
            name = future_to_name[future]

            try:
                answer, error = future.result()

                if answer:
                    answers[name] = answer
                    print(
                        f"{name} succeeded. "
                        f"Answer length: {len(answer)} characters."
                    )
                else:
                    errors[name] = error or "Unknown provider error."

            except Exception as exc:
                errors[name] = str(exc)
                print(f"{name} failed unexpectedly: {exc}")

    print("\n--- PROVIDER SUMMARY ---")
    print("Valid answers:", list(answers.keys()))
    print("Failed providers:", list(errors.keys()))
    print("--- END PROVIDER SUMMARY ---\n")

    if not answers:
        details = "; ".join(
            f"{name}: {error}"
            for name, error in errors.items()
        )
        raise RuntimeError(
            "No provider returned an answer that passed validation. "
            + details
        )

    return answers
