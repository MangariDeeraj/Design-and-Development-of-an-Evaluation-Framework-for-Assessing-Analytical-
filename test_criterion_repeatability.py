
import csv
from pathlib import Path
from statistics import mean, pstdev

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

NUMBER_OF_RUNS = 5


def main():
    results = []

    print("=" * 60)
    print("EVALUATOR REPEATABILITY TEST")
    print("=" * 60)
    print(f"Evaluating the same answer {NUMBER_OF_RUNS} times.")
    print("This requires five Gemini API calls.\n")

    for run_number in range(1, NUMBER_OF_RUNS + 1):
        print(f"Run {run_number}/{NUMBER_OF_RUNS}")

        evaluation = evaluate_one_answer(
            question=QUESTION,
            answer=ANSWER,
            papers=PAPERS
        )

        total_score = 0

        for criterion, details in evaluation.items():
            score = details["score"]
            reason = details["reason"]
            total_score += score

            results.append({
                "run": run_number,
                "criterion": criterion,
                "score": score,
                "reason": reason
            })

            print(f"  {criterion}: {score}/5")

        percentage = round(total_score / 40 * 100, 2)

        print(f"  Total: {total_score}/40 ({percentage}%)\n")

    output_path = Path(__file__).with_name(
        "criterion_repeatability_results.csv"
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["run", "criterion", "score", "reason"]
        )
        writer.writeheader()
        writer.writerows(results)

    print("=" * 60)
    print("REPEATABILITY SUMMARY")
    print("=" * 60)

    run_totals = []

    for run_number in range(1, NUMBER_OF_RUNS + 1):
        scores = [
            row["score"]
            for row in results
            if row["run"] == run_number
        ]

        total = sum(scores)
        percentage = total / 40 * 100
        run_totals.append(percentage)

        print(
            f"Run {run_number}: {total}/40 "
            f"({percentage:.2f}%)"
        )

    print(f"\nMean percentage: {mean(run_totals):.2f}%")
    print(f"Population standard deviation: {pstdev(run_totals):.2f}")
    print(
        f"Score range: "
        f"{max(run_totals) - min(run_totals):.2f} percentage points"
    )

    print("\nCriterion-level variation:")

    for criterion in evaluation.keys():
        criterion_scores = [
            row["score"]
            for row in results
            if row["criterion"] == criterion
        ]

        print(
            f"{criterion}: mean={mean(criterion_scores):.2f}/5, "
            f"SD={pstdev(criterion_scores):.2f}"
        )

    print(f"\nDetailed results saved to:\n{output_path}")
    print("The script does not intentionally modify the database.")


if __name__ == "__main__":
    main()
