
import csv
from pathlib import Path
from statistics import mean, pstdev

from evaluation_service import evaluate_one_answer
from rubric import RUBRIC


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

ANSWERS = {
    "weak": """
    The studies have different results. One treatment may work
    and another may not. More research is needed to decide which
    study is correct.
    """,

    "moderate": """
    The studies should be compared by examining their patient
    populations, treatment doses, comparison groups, outcomes,
    and limitations. Differences in dose and patient condition
    may help explain the results. Conclusions should be limited
    to the evidence reported in each study.
    """,

    "strong": """
    The findings should not be treated as a direct contradiction
    without considering the differences in treatment dose and
    patient population. The 2020 report found benefit from
    dexamethasone 6 mg daily among patients receiving oxygen or
    invasive ventilation, but no clear benefit among those
    receiving no respiratory support. The 2023 study examined
    a higher-dose regimen in hypoxic patients not receiving
    ventilatory support and reported higher mortality in the
    higher-dose group: 19% versus 12%, with a relative risk of
    1.59 (95% CI 1.20–2.10). It also reported more non-COVID
    pneumonia and hyperglycaemia. These results suggest that
    dose and clinical context matter. However, the studies
    should not be compared as if they tested identical
    populations and regimens. Conclusions should reflect the
    reported evidence, acknowledge limitations, avoid unsupported
    causal claims, and identify the need for further investigation.
    """
}

RUNS_PER_ANSWER = 3

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "answer_quality_results.csv"
)


def main():
    all_results = []

    for quality, answer in ANSWERS.items():
        print("\n" + "=" * 55)
        print(f"ANSWER QUALITY: {quality.upper()}")
        print("=" * 55)

        quality_results = []

        for run_number in range(1, RUNS_PER_ANSWER + 1):
            print(f"\nRun {run_number} of {RUNS_PER_ANSWER}")

            evaluation = evaluate_one_answer(
                question=QUESTION,
                answer=answer,
                papers=PAPERS
            )

            scores = {
                criterion: evaluation[criterion]["score"]
                for criterion in RUBRIC
            }

            total = sum(scores.values())
            maximum = len(RUBRIC) * 5
            percentage = round(total / maximum * 100, 2)

            result = {
                "quality": quality,
                "run": run_number,
                **scores,
                "total_score": total,
                "maximum_score": maximum,
                "percentage": percentage
            }

            quality_results.append(result)
            all_results.append(result)

            print(f"Score: {total}/{maximum} ({percentage:.2f}%)")

        average_score = mean(
            item["percentage"] for item in quality_results
        )

        print(f"\n{quality.title()} answer average: {average_score:.2f}%")

    fieldnames = [
        "quality",
        "run",
        *RUBRIC.keys(),
        "total_score",
        "maximum_score",
        "percentage"
    ]

    with OUTPUT_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_results)

    print("\n" + "=" * 55)
    print("ANSWER QUALITY COMPARISON")
    print("=" * 55)

    averages = {}

    for quality in ANSWERS:
        values = [
            item["percentage"]
            for item in all_results
            if item["quality"] == quality
        ]
        averages[quality] = mean(values)

        print(
            f"{quality.title()}: mean={mean(values):.2f}%, "
            f"highest={max(values):.2f}%, "
            f"lowest={min(values):.2f}%, "
            f"SD={pstdev(values):.2f}"
        )

    print("\nDoes the score increase with answer quality?")

    if (
        averages["weak"]
        < averages["moderate"]
        < averages["strong"]
    ):
        print("Yes: scores increased in the expected order.")
    else:
        print(
            "Not fully: scores did not increase in the expected "
            "order. Inspect the scores and evaluation reasons."
        )

    print(f"\nResults saved to:\n{OUTPUT_FILE}")
    print("The evaluation database is not modified by this script.")


if __name__ == "__main__":
    main()
