
import os
import time
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY not found in .env")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
    timeout=60.0,
    max_retries=2,
)

MODEL_NAME = "openrouter/free"

MIN_ANSWER_CHARACTERS = 500
MAX_ATTEMPTS = 3


def build_prompt(question, papers=""):
    """Build a research-answer prompt."""
    if papers and papers.strip():
        return f"""
You are an AI research assistant. Answer the research question
using the supplied research material.

RESEARCH QUESTION:
{question}

RESEARCH EVIDENCE:
<paper_evidence>
{papers}
</paper_evidence>

REQUIREMENTS:
1. Answer every important part of the research question.
2. Explain causes, mechanisms, and logical relationships.
3. Compare relevant approaches or findings where appropriate.
4. Discuss limitations, uncertainties, and trade-offs.
5. Identify research gaps only when justified; label inferences.
6. Support important factual claims with the supplied material.
7. Do not invent findings, statistics, quotations, or citations.
8. Distinguish source findings from your own interpretations.
9. If evidence is insufficient, explain what is missing.
10. Write a complete answer with an introduction, analytical body,
    and conclusion.
11. Finish all sentences and sections. Do not stop mid-sentence.
12. Do not output a safety label or status message instead of an answer.

Aim for approximately 350–500 words when the question and evidence
allow it. Prioritize completeness and accuracy over word count.
"""
    return f"""
You are an AI research assistant.

RESEARCH QUESTION:
{question}

Explain the relevant concepts, causal relationships, comparisons,
limitations, implications, and conclusions.

Do not invent research citations or statistics.
Write a complete answer with an introduction, analytical body,
and conclusion. Finish all sentences and sections.

Aim for approximately 350–500 words when appropriate.
Return the research answer itself, not a status message.
"""


def validate_research_answer(answer):
    """
    Check for empty, short, error-like, or obviously unfinished answers.

    This is a heuristic check, not proof of factual correctness or
    complete coverage of every part of the research question.
    """
    if not isinstance(answer, str) or not answer.strip():
        return False, "The response was empty."

    text = answer.strip()
    normalized = text.lower().strip(" .!\"'")

    invalid_responses = {
        "user safety: safe",
        "safe",
        "unsafe",
        "user safety: unsafe",
        "request is safe",
    }

    if normalized in invalid_responses:
        return False, "The response was a status label, not an answer."

    if len(text) < MIN_ANSWER_CHARACTERS:
        return False, (
            f"The response was too short ({len(text)} characters)."
        )

    # Reject common unfinished endings. These checks are intentionally
    # conservative and cannot detect every incomplete answer.
    unfinished_endings = (
        " and",
        " or",
        " because",
        " such as",
        " including",
        " which",
        " that",
        " with",
        " of",
        " for",
        " to",
        " by",
        " through",
        " compared with",
    )

    lower_text = text.lower().rstrip()

    if lower_text.endswith((",", ":", ";", "—", "-")):
        return False, "The response ends with unfinished punctuation."

    if any(lower_text.endswith(ending) for ending in unfinished_endings):
        return False, "The response appears to end mid-sentence."

    # If a response contains sentence-ending punctuation, a final
    # sentence should normally finish with punctuation too.
    if re_has_sentence_ending(text) and not text.endswith((".", "!", "?", '"', "'", ")", "]")):
        return False, "The response may have been truncated."

    return True, "Basic completeness checks passed."


def re_has_sentence_ending(text):
    """Return whether the answer contains sentence-ending punctuation."""
    return any(mark in text for mark in (".", "!", "?"))


def ask_openrouter(question, papers=""):
    """Generate an answer and retry when basic validation fails."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("The research question cannot be empty.")

    prompt = build_prompt(question.strip(), papers)

    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            # Later attempts explicitly request a complete replacement.
            retry_instruction = ""
            if attempt > 1:
                retry_instruction = """
Your previous response was rejected because it was too short or
appeared incomplete. Generate a complete replacement answer.
Cover all parts of the question, finish every section, and include
a clear conclusion. Do not merely continue the previous response.
"""

            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a research assistant. Provide a "
                            "complete, substantive answer. Do not output "
                            "a safety-status label as a substitute for "
                            "the research answer."
                        ),
                    },
                    {
                        "role": "user",
                        "content": prompt + retry_instruction,
                    },
                ],
                temperature=0.2,
                max_tokens=1800,
            )

            answer = response.choices[0].message.content or ""
            is_valid, reason = validate_research_answer(answer)

            if is_valid:
                print(
                    f"OpenRouter succeeded using {MODEL_NAME}. "
                    f"Answer length: {len(answer)} characters."
                )
                return answer.strip()

            last_error = reason
            print(
                f"OpenRouter validation failed on attempt "
                f"{attempt}/{MAX_ATTEMPTS}: {reason}"
            )

        except Exception as error:
            last_error = f"{type(error).__name__}: {error}"
            print(
                f"OpenRouter error on attempt "
                f"{attempt}/{MAX_ATTEMPTS}: {last_error}"
            )

        if attempt < MAX_ATTEMPTS:
            time.sleep(1)

    raise RuntimeError(
        "OpenRouter could not provide a sufficiently complete answer "
        f"after {MAX_ATTEMPTS} attempts. Last issue: {last_error}"
    )
