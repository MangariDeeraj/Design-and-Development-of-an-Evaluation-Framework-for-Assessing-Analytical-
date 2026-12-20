import csv
import json
from pathlib import Path
from statistics import mean

from evaluation_service import evaluate_one_answer
from rubric import RUBRIC


BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "human_validation_dataset.csv"
OUTPUT_FILE = BASE_DIR / "human_validation_results.csv"


HUMAN_SCORE_COLUMNS = {
    "understanding": "human_understanding",
    "reasoning": "human_reasoning",
    "evidence": "human_evidence",
    "comparison": "human_comparison",
    "synthesis": "human_synthesis",
    "critical_analysis": "human_critical_analysis",
    "research_gap": "human_research_gap",
    "insight": "human_insight",
}


QUESTION = """
When two scientific studies reach different conclusions about
the same intervention, how should a research assistant evaluate
the evidence, explain the disagreement, and determine what
conclusions are justified?
"""

PAPERS = """
Study 1: The RECOVERY trial preliminary report (2020) examined
dexamethasone 6 mg daily for up to 10 days. It reported benefit
among hospitalized patients receiving invasive ventilation or
oxygen, but no clear benefit among patients receiving no
respiratory support.

Study 2: The RECOVERY higher-dose corticosteroid study (2023)
examined a higher-dose regimen in hypoxic patients not receiving
ventilatory support. Mortality was 19% in the higher-dose group
and 12% in the usual-care group, with a reported relative risk
of 1.59 (95% CI 1.20–2.10). More non-COVID pneumonia and
hyperglycaemia were reported in the higher-dose group.
"""


def validate_human_scores(row, line_number):
    scores = {}

    for criterion, column in HUMAN_SCORE_COLUMNS.items():
        value = (row.get(column) or "").strip()

        if not value:
            raise ValueError(
                f"Missing {column} in CSV row {line_number}."
            )

        try:
            score = int(value)
        except ValueError:
            raise ValueError(
                f"{column} must be an integer from 1 to 5 "
                f"in CSV row {line_number}."
            )

        if score < 1 or score > 5:
            raise ValueError(
                f"{column} must be between 1 and 5 "
                f"in CSV row {line_number}."
            )

        scores[criterion] = score

    return scores


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_FILE}"
        )

    with INPUT_FILE.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    if not rows:
        raise ValueError("The human-validation CSV is empty.")

    required_columns = {
        "answer_id",
        "answer_quality",
        "answer_text",
        *HUMAN_SCORE_COLUMNS.values(),
    }

    missing_columns = required_columns - set(reader.fieldnames or [])

    if missing_columns:
        raise ValueError(
            "Missing CSV columns: "
            + ", ".join(sorted(missing_columns))
        )

    results = []

    for line_number, row in enumerate(rows, start=2):
        answer_id = (row.get("answer_id") or "").strip()
        quality = (row.get("answer_quality") or "").strip()
        answer = (row.get("answer_text") or "").strip()

        if not answer:
            raise ValueError(
                f"Missing answer_text in CSV row {line_number}."
            )

        human_scores = validate_human_scores(row, line_number)

        print("\n" + "=" * 60)
        print(f"Answer: {answer_id} ({quality})")
        print("Evaluating with Gemini...")

        evaluation = evaluate_one_answer(
            question=QUESTION,
            answer=answer,
            papers=PAPERS,
        )

        output_row = {
            "answer_id": answer_id,
            "answer_quality": quality,
        }

        differences = []

        for criterion in RUBRIC:
            ai_score = int(evaluation[criterion]["score"])
            human_score = human_scores[criterion]

            if not 1 <= ai_score <= 5:
                raise ValueError(
                    f"Gemini returned an invalid score for "
                    f"{criterion}: {ai_score}"
                )

            difference = ai_score - human_score
            absolute_difference = abs(difference)
            differences.append(absolute_difference)

            output_row[f"ai_{criterion}"] = ai_score
            output_row[f"human_{criterion}"] = human_score
            output_row[f"difference_{criterion}"] = difference
            output_row[f"absolute_error_{criterion}"] = (
                absolute_difference
            )

            print(
                f"{criterion}: Human={human_score}, "
                f"Gemini={ai_score}, "
                f"Absolute error={absolute_difference}"
            )

        human_total = sum(human_scores.values())
        ai_total = sum(
            int(evaluation[criterion]["score"])
            for criterion in RUBRIC
        )
        maximum_score = len(RUBRIC) * 5
        mae = mean(differences)

        output_row["human_total"] = human_total
        output_row["ai_total"] = ai_total
        output_row["maximum_score"] = maximum_score
        output_row["human_percentage"] = round(
            human_total / maximum_score * 100, 2
        )
        output_row["ai_percentage"] = round(
            ai_total / maximum_score * 100, 2
        )
        output_row["mean_absolute_error"] = round(mae, 3)

        results.append(output_row)

        print(f"Human total: {human_total}/{maximum_score}")
        print(f"Gemini total: {ai_total}/{maximum_score}")
        print(f"Mean absolute error: {mae:.3f} points")

    fieldnames = list(results[0].keys())

    with OUTPUT_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    overall_mae = mean(
        row["mean_absolute_error"] for row in results
    )

    print("\n" + "=" * 60)
    print("HUMAN VALIDATION SUMMARY")
    print("=" * 60)
    print(f"Answers evaluated: {len(results)}")
    print(f"Overall mean absolute error: {overall_mae:.3f}")
    print(f"Results saved to: {OUTPUT_FILE}")
    print(
        "\nInterpretation: MAE is the average absolute difference "
        "between human and Gemini scores on the 1–5 scale. "
        "Lower values indicate closer agreement for this dataset."
    )
    print(
        "This small experiment is preliminary and does not, by "
        "itself, establish evaluator reliability or validity."
    )


if __name__ == "__main__":
    main()