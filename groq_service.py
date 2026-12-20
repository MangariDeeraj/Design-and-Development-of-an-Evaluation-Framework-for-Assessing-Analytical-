
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

# Load environment variables from this project's .env file
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE, override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


def ask_groq(question, papers=""):
    """Generate a research answer using Groq."""

    if client is None:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Check the project's .env file."
        )

    if not question or not question.strip():
        raise ValueError("The research question cannot be empty.")

    prompt = f"""
You are an AI research assistant.

Analyze the question and discuss:
1. Understanding
2. Reasoning
3. Evidence and supporting details
4. Comparison
5. Synthesis
6. Critical analysis
7. Research gaps
8. Insights and future research directions

Do not invent citations, studies, or statistics.
Distinguish supplied evidence from general knowledge.

Research question:
{question}

Research papers or evidence:
{papers if papers else "No research papers or evidence were supplied."}
"""

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Provide structured, analytical, "
                        "evidence-aware research answers."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1800,
        )

        answer = response.choices[0].message.content

        if not answer or not answer.strip():
            raise RuntimeError("Groq returned an empty answer.")

        return answer.strip()

    except Exception as exc:
        raise RuntimeError(
            f"Groq generation failed: {type(exc).__name__}: {exc}"
        ) from exc
