
import csv
from pathlib import Path
from statistics import mean

from evaluation_service import evaluate_one_answer


QUESTION = (
    "When two scientific studies reach different conclusions about "
    "the same intervention, how should a research assistant evaluate "
    "the evidence, explain the disagreement, and determine what "
    "conclusions are justified?"
)

PAPERS = """
Study A: The RECOVERY Collaborative Group (2020) investigated
low-dose dexamethasone, 6 mg daily for up to 10 days, in hospitalized
COVID-19 patients. Benefit was reported among patients receiving
invasive ventilation or oxygen, with no clear benefit among patients
not receiving respiratory support.

Study B: The RECOVERY Collaborative Group (2023) investigated a
higher-dose corticosteroid regimen in hypoxic hospitalized COVID-19
patients not receiving ventilatory support. The regimen was 20 mg daily
for 5 days followed by 10 mg daily for 5 days. Mortality was 19% in
the higher-dose group versus 12% in the usual-care group, with a
relative risk of 1.59 (95% confidence interval 1.20 to 2.10).
More non-COVID pneumonia and hyperglycaemia occurred in the
higher-dose group.

The studies used different doses and patient populations.
Their findings should not automatically be treated as a direct
contradiction.
"""

ANSWER = """
The two studies should not automatically be considered contradictory.
The 2020 report examined low-dose dexamethasone and reported benefit
among patients receiving respiratory support, with no clear benefit
among patients who did not require respiratory support. The 2023
report examined a higher-dose regimen in hypoxic patients not receiving
ventilatory support and reported higher mortality in the higher-dose
group, along with more non-COVID pneumonia and hyperglycaemia.

The studies differ in dose and patient population, so their results
must be interpreted in context rather than combined into a single
general recommendation. A careful evaluation should compare the study
populations, interventions, outcomes, and limitations before deciding
what conclusions are justified.

Further research could investigate how treatment effects vary by dose
and respiratory-support status. This is a proposed research direction,
not proof that no other studies have addressed the question.
"""

CRITERIA = [
    "understanding",
    "reasoning",
    "evidence",
    "comparison",
    "synthesis",
    "critical_analysis",
    "research_gap",
    "insight",
]

# DEMONSTRATION VALUES ONLY.
# Replace these with your own independent human judgments
# before calculating or reporting validation agreement.
HUMAN_SCORES = {
    "understanding": 4,
    "reasoning": 4,
    "evidence": 4,
    "comparison": 4,
    "synthesis": 4,
    "critical_analysis": 3,
    "research_gap": 4,
    "insight": 4,
}


def validate_human_scores(scores):
    if set(scores) != set(CRITERIA):
        raise ValueError("Human scores must contain all eight criteria.")

    for criterion, score in scores.items():
        if type(score) is not int or not 1 <= score <= 5:
            raise ValueError(
                f"Invalid human score for {criterion}: {score}"
            )


def main():
    validate_human_scores(HUMAN_SCORES)

    print("Running AI evaluation...")
    ai_scores = evaluate_one_answer(
        question=QUESTION,
        answer=ANSWER,
        papers=PAPERS,
    )

    rows = []

    for criterion in CRITERIA:
        ai_score = ai_scores[criterion]["score"]
        human_score = HUMAN_SCORES[criterion]
        difference = ai_score - human_score

        rows.append({
            "criterion": criterion,
            "ai_score": ai_score,
            "human_score": human_score,
            "difference_ai_minus_human": difference,
            "absolute_difference": abs(difference),
            "human_scores_are_demo": "YES",
        })

    ai_total = sum(row["ai_score"] for row in rows)
    human_total = sum(row["human_score"] for row in rows)
    mean_absolute_difference = mean(
        row["absolute_difference"] for row in rows
    )

    output_path = Path(__file__).with_name(
        "human_validation_results.csv"
    )

    with output_path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "criterion",
                "ai_score",
                "human_score",
                "difference_ai_minus_human",
                "absolute_difference",
                "human_scores_are_demo",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\nCriterion comparison")
    print("-" * 65)

    for row in rows:
        print(
            f"{row['criterion']}: "
            f"AI={row['ai_score']}/5, "
            f"human={row['human_score']}/5, "
            f"difference={row['difference_ai_minus_human']:+d}"
        )

    print("\nSummary")
    print(f"AI total: {ai_total}/40 ({ai_total / 40 * 100:.2f}%)")
    print(
        f"Human total: {human_total}/40 "
        f"({human_total / 40 * 100:.2f}%)"
    )
    print(
        "Mean absolute criterion difference: "
        f"{mean_absolute_difference:.2f} points out of 5"
    )

    print(f"\nResults saved to: {output_path}")
    print("\nIMPORTANT: These human scores are demonstrations only.")
    print("Do not report these results as actual human validation.")


if __name__ == "__main__":
    main()
