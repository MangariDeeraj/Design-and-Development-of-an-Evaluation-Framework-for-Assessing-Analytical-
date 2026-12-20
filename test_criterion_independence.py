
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
COVID-19 patients. The report found benefit among patients receiving
invasive mechanical ventilation or oxygen. It found no clear benefit
among patients who did not require respiratory support.

Study B: The RECOVERY Collaborative Group (2023) investigated a
higher-dose corticosteroid regimen in hypoxic hospitalized COVID-19
patients who were not receiving ventilatory support. The regimen was
20 mg daily for 5 days followed by 10 mg daily for 5 days.
Mortality was 19% in the higher-dose group versus 12% in the
usual-care group, with a relative risk of 1.59
(95% confidence interval 1.20 to 2.10). More non-COVID pneumonia
and hyperglycaemia occurred in the higher-dose group.

These studies used different corticosteroid doses and patient
populations. Their findings should not automatically be interpreted
as a direct contradiction.
"""


TEST_CASES = {
    "reasoning_strong_evidence_weak": """
The two studies should not automatically be considered contradictory.
A research assistant should examine whether the populations, treatment
doses, and outcomes were comparable. If they differ, the apparent
disagreement may reflect different clinical circumstances rather than
inconsistent evidence. The appropriate conclusion depends on how
closely the study designs and populations match the question being
asked. Further investigation should determine which differences are
most relevant before drawing a conclusion.

This answer does not provide specific numerical findings or explain
which claims can be verified from the supplied studies.
""",

    "evidence_strong_comparison_weak": """
The supplied reports provide specific findings. The 2020 report
describes low-dose dexamethasone at 6 mg daily for up to 10 days and
reports benefit among patients receiving oxygen or invasive ventilation,
with no clear benefit among patients without respiratory support.
The 2023 report describes a higher-dose regimen of 20 mg daily for
5 days followed by 10 mg daily for 5 days. Mortality was 19% versus
12%, with a relative risk of 1.59 and a 95% confidence interval of
1.20 to 2.10. More non-COVID pneumonia and hyperglycaemia occurred
in the higher-dose group.

These figures should be reported carefully and should not be extended
to patient groups that the studies did not investigate.
""",

    "summary_strong_critical_analysis_weak": """
The 2020 study examined low-dose dexamethasone and reported benefit
in patients receiving respiratory support. The 2023 study examined
a higher-dose regimen in hypoxic patients not receiving ventilatory
support and reported higher mortality in the higher-dose group.
The two reports describe different doses and patient populations.

The studies therefore provide information about different treatment
settings. Their results can be summarized separately before a
conclusion is drawn.
""",

    "research_gap_strong": """
The supplied studies describe outcomes for particular doses and
patient groups, but they do not establish the optimal corticosteroid
dose for every hospitalized COVID-19 population. A research gap worth
investigating is whether treatment effects differ across more precisely
defined levels of respiratory support and patient characteristics.
Future research should specify these groups in advance, use suitable
comparators, and report both benefits and adverse outcomes.

This is a proposed research question based on the limits of the
information supplied, not proof that no other study has investigated it.
"""
}


def main():
    results = []

    print("=" * 65)
    print("CRITERION INDEPENDENCE TEST")
    print("=" * 65)
    print("Four answers will be evaluated by Gemini.")
    print("This may consume API quota.\n")

    for case_name, answer in TEST_CASES.items():
        print(f"\nEvaluating: {case_name}")

        evaluation = evaluate_one_answer(
            question=QUESTION,
            answer=answer,
            papers=PAPERS
        )

        total_score = sum(
            details["score"]
            for details in evaluation.values()
        )

        for criterion, details in evaluation.items():
            print(f"  {criterion}: {details['score']}/5")
            print(f"    Reason: {details['reason']}")

            results.append({
                "test_case": case_name,
                "criterion": criterion,
                "score": details["score"],
                "reason": details["reason"]
            })

        percentage = round(total_score / 40 * 100, 2)

        print(f"  Total: {total_score}/40 ({percentage}%)")

    output_path = Path(__file__).with_name(
        "criterion_independence_results.csv"
    )

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "test_case",
                "criterion",
                "score",
                "reason"
            ]
        )
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 65)
    print("SUMMARY BY TEST CASE")
    print("=" * 65)

    for case_name in TEST_CASES:
        case_scores = [
            row["score"]
            for row in results
            if row["test_case"] == case_name
        ]

        print(
            f"{case_name}: "
            f"mean={mean(case_scores):.2f}/5, "
            f"total={sum(case_scores)}/40"
        )

    print("\nDetailed results saved to:")
    print(output_path)
    print("The script does not intentionally modify the database.")


if __name__ == "__main__":
    main()
