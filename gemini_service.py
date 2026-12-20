import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=api_key)


def ask_gemini(question, papers=""):

    if papers.strip():

        prompt = f"""
You are an AI research assistant.

Answer the following research question using the provided
research evidence.

RESEARCH QUESTION:
{question}

RESEARCH PAPERS / EVIDENCE:
{papers}

Instructions:

1. Directly answer the research question.
2. Use the provided research evidence.
3. Compare findings, methods, or approaches where relevant.
4. Explain important relationships and reasons.
5. Identify limitations or contradictions when supported by the evidence.
6. Identify possible research gaps when supported by the evidence.
7. Do not invent research findings or citations.
8. Clearly distinguish conclusions from information directly supported by the evidence.
9. Provide a well-structured analytical answer.
"""

    else:

        prompt = f"""
You are an AI research assistant.

Answer the following research question:

{question}

Provide a detailed and analytical answer.

Explain:
- important concepts
- reasons and relationships
- comparisons
- strengths and weaknesses
- limitations
- possible research gaps
- meaningful conclusions

Do not invent specific research citations.
"""

    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt
    )

    return interaction.output_text