
import csv
from pathlib import Path
from statistics import mean, pstdev

from evaluation_service import evaluate_one_answer
from rubric import RUBRIC


PAPERS = """
Study 1: The RECOVERY trial preliminary report (2020) examined
dexamethasone 6 mg daily for up to 10 days. It reported benefit
among hospitalized patients receiving invasive ventilation or
oxygen, but no clear benefit among patients receiving no
respiratory support.

Study 2: The RECOVERY higher-dose corticosteroid study (2023)
examined a higher-dose regimen in hypoxic patients not receiving
ventilatory support. Mortality was 19% in the higher-dose group
and 12% in the usual-care group. The reported relative risk was
1.59 (95% CI 1.20-2.10). More non-COVID pneumonia and
hyperglycaemia were reported in the higher-dose group.
"""

QUESTIONS = [
    {
        "question": "How should researchers compare two studies that reach different conclusions?",
        "weak": "The studies disagree. More research is needed.",
        "moderate": (
            "Researchers should compare study populations, methods, "
            "interventions, outcomes, and limitations before deciding "
            "whether the findings truly conflict."
        ),
        "strong": (
            "Researchers should compare populations, eligibility criteria, "
            "interventions, doses, controls, outcome definitions, follow-up, "
            "and uncertainty. They should check whether the studies answer "
            "the same question, assess risk of bias, and examine whether "
            "differences in design or participants explain the findings. "
            "Conclusions should reflect the strength and limits of the "
            "evidence, and unresolved disagreement should be reported."
        ),
    },
    {
        "question": "How can a research assistant assess the reliability of scientific evidence?",
        "weak": "Check whether the study looks reliable and trust good studies.",
        "moderate": (
            "Assess the study design, sample size, methods, results, "
            "limitations, and whether the conclusions match the findings."
        ),
        "strong": (
            "Assess the research question, design, sampling, measurement "
            "quality, missing data, statistical uncertainty, conflicts of "
            "interest, and risk of bias. Check whether the analysis supports "
            "the conclusions and whether independent studies replicate the "
            "findings. Distinguish association from causation and report "
            "uncertainty rather than treating one study as definitive."
        ),
    },
    {
        "question": "How should conflicting results from multiple studies be synthesized?",
        "weak": "Summarize each study and choose the result that seems right.",
        "moderate": (
            "Compare the studies' methods, populations, outcomes, and "
            "limitations. Explain possible reasons for differences and "
            "avoid conclusions unsupported by the evidence."
        ),
        "strong": (
            "First establish whether the studies address comparable "
            "populations, interventions, outcomes, and time periods. "
            "Compare effect estimates and uncertainty, assess study quality, "
            "and investigate heterogeneity. Separate consistent findings "
            "from unresolved conflicts, avoid selecting results based only "
            "on preference, and state what conclusions are justified by "
            "the combined evidence and what remains uncertain."
        ),
    },
    {
        "question": "How can researchers identify a research gap from existing literature?",
        "weak": "Find something that researchers have not studied.",
        "moderate": (
            "Review previous studies to find unanswered questions, "
            "limitations, underrepresented populations, and inconsistent "
            "results."
        ),
        "strong": (
            "Systematically map what is known, the methods and populations "
            "covered, and where findings remain inconsistent or uncertain. "
            "Check whether an apparent gap has already been addressed by "
            "recent work. Explain why the gap matters theoretically or "
            "practically, define a focused research question, and identify "
            "evidence that could address it. Distinguish a genuine gap from "
            "a topic that is merely unfamiliar."
        ),
    },
    {
        "question": "How should a research assistant avoid unsupported scientific claims?",
        "weak": "It should only give correct information and not make things up.",
        "moderate": (
            "Support claims with sources, check that sources are relevant, "
            "and mention uncertainty and study limitations."
        ),
        "strong": (
            "Link each important claim to relevant source evidence and "
            "verify that the source supports the exact statement. Preserve "
            "study populations, numerical results, and uncertainty. "
            "Distinguish reported findings from interpretation, association "
            "from causation, and established evidence from speculation. "
            "Disclose missing or conflicting evidence and avoid conclusions "
            "that go beyond the sources."
        ),
    },
]

RUNS_PER_ANSWER = 3

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "multiple_question_results.csv"
)


def main():
    results = []

    for question_number, item in enumerate(QUESTIONS, start=1):
        for quality in ("weak", "moderate", "strong"):
            print(
                f"\nQuestion {question_number}/"
                f"{len(QUESTIONS)} | {quality.upper()}"
            )

            for run_number in range(1, RUNS_PER_ANSWER + 1):
                evaluation = evaluate_one_answer(
                    question=item["question"],
                    answer=item[quality],
                    papers=PAPERS
                )

                scores = {
                    criterion: evaluation[criterion]["score"]
                    for criterion in RUBRIC
                }

                total = sum(scores.values())
                maximum = len(RUBRIC) * 5
                percentage = round(total / maximum * 100, 2)

                results.append({
                    "question_number": question_number,
                    "question": item["question"],
                    "quality": quality,
                    "run": run_number,
                    **scores,
                    "total_score": total,
                    "maximum_score": maximum,
                    "percentage": percentage,
                })

                print(
                    f"Run {run_number}: "
                    f"{total}/{maximum} ({percentage:.2f}%)"
                )

    fieldnames = [
        "question_number",
        "question",
        "quality",
        "run",
        *RUBRIC.keys(),
        "total_score",
        "maximum_score",
        "percentage",
    ]

    with OUTPUT_FILE.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 55)
    print("AVERAGE SCORE BY ANSWER QUALITY")
    print("=" * 55)

    averages = {}

    for quality in ("weak", "moderate", "strong"):
        values = [
            row["percentage"]
            for row in results
            if row["quality"] == quality
        ]

        averages[quality] = mean(values)

        print(
            f"{quality.title()}: mean={mean(values):.2f}%, "
            f"SD={pstdev(values):.2f}"
        )

    print("\nAVERAGE SCORE BY QUALITY AND QUESTION")

    for question_number in range(1, len(QUESTIONS) + 1):
        print(f"\nQuestion {question_number}:")

        for quality in ("weak", "moderate", "strong"):
            values = [
                row["percentage"]
                for row in results
                if row["question_number"] == question_number
                and row["quality"] == quality
            ]
            print(f"  {quality.title()}: {mean(values):.2f}%")

    print("\nOverall ordering:")

    if (
        averages["weak"]
        < averages["moderate"]
        < averages["strong"]
    ):
        print("Weak < Moderate < Strong")
    else:
        print(
            "Expected ordering was not achieved overall. "
            "Inspect the per-question results."
        )

    print(f"\nCSV saved to:\n{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
