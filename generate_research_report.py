
import csv
from pathlib import Path
from statistics import mean, pstdev
from datetime import datetime

PROJECT_DIR = Path(__file__).resolve().parent

INPUT_FILES = {
    "criterion_independence": "criterion_independence_results.csv",
    "criterion_repeatability": "criterion_repeatability_results.csv",
    "answer_quality": "answer_quality_results.csv",
}


def read_csv(filename):
    path = PROJECT_DIR / filename

    if not path.exists():
        print(f"WARNING: Missing file: {filename}")
        return []

    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def to_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def write_section(report, title, content):
    report.write(f"\n{title}\n")
    report.write("=" * len(title) + "\n")
    report.write(content + "\n")


def summarize_repeatability(rows):
    if not rows:
        return "No repeatability data was available."

    run_totals = {}

    for row in rows:
        run = row.get("run")
        score = to_number(row.get("score"))

        if run is not None and score is not None:
            run_totals.setdefault(run, []).append(score)

    if not run_totals:
        return (
            "The CSV does not contain the expected run and score "
            "columns for this summary."
        )

    percentages = []

    for run, scores in sorted(
        run_totals.items(),
        key=lambda item: int(item[0])
    ):
        total = sum(scores)
        maximum = len(scores) * 5
        percentage = total / maximum * 100
        percentages.append(percentage)

    lines = [
        f"Number of runs: {len(percentages)}",
        f"Mean percentage: {mean(percentages):.2f}%",
        f"Population standard deviation: {pstdev(percentages):.2f}",
        (
            "Score range: "
            f"{max(percentages) - min(percentages):.2f} percentage points"
        ),
        "",
        "Run results:",
    ]

    for index, percentage in enumerate(percentages, start=1):
        lines.append(f"Run {index}: {percentage:.2f}%")

    return "\n".join(lines)


def summarize_criterion_independence(rows):
    if not rows:
        return "No criterion-independence data was available."

    groups = {}

    for row in rows:
        case = row.get("test_case", "Unknown")
        score = to_number(row.get("score"))

        if score is not None:
            groups.setdefault(case, []).append(score)

    if not groups:
        return "No valid criterion scores were found."

    lines = []

    for case, scores in groups.items():
        total = sum(scores)
        maximum = len(scores) * 5
        percentage = total / maximum * 100

        lines.append(
            f"{case}: {total:.0f}/{maximum} "
            f"({percentage:.2f}%), "
            f"mean criterion score {mean(scores):.2f}/5"
        )

    return "\n".join(lines)


def summarize_answer_quality(rows):
    if not rows:
        return "No answer-quality data was available."

    groups = {}

    for row in rows:
        quality = row.get("quality", "Unknown")
        percentage = to_number(row.get("percentage"))

        if percentage is not None:
            groups.setdefault(quality, []).append(percentage)

    if not groups:
        return (
            "No percentage column was found. Check the CSV column names."
        )

    lines = []

    for quality, values in groups.items():
        lines.append(
            f"{quality}: mean={mean(values):.2f}%, "
            f"population SD={pstdev(values):.2f}, "
            f"runs={len(values)}"
        )

    if all(name in groups for name in ("weak", "moderate", "strong")):
        weak_mean = mean(groups["weak"])
        moderate_mean = mean(groups["moderate"])
        strong_mean = mean(groups["strong"])

        lines.append("")
        if weak_mean < moderate_mean < strong_mean:
            lines.append(
                "Observed ordering: weak < moderate < strong."
            )
        else:
            lines.append(
                "The expected weak < moderate < strong ordering "
                "was not fully observed."
            )

    return "\n".join(lines)


def main():
    print("Reading experiment results...")

    independence = read_csv(INPUT_FILES["criterion_independence"])
    repeatability = read_csv(INPUT_FILES["criterion_repeatability"])
    quality = read_csv(INPUT_FILES["answer_quality"])

    output_path = PROJECT_DIR / "research_results_report.txt"

    with output_path.open("w", encoding="utf-8") as report:
        report.write(
            "AI RESEARCH ASSISTANT EVALUATION FRAMEWORK\n"
            "PRELIMINARY EXPERIMENTAL RESULTS REPORT\n"
        )
        report.write("=" * 55 + "\n")
        report.write(
            "Generated: "
            + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            + "\n"
        )

        report.write(
            "\nPurpose\n"
            "-------\n"
            "This report summarizes preliminary experiments examining "
            "criterion differentiation, repeatability, and the ability "
            "to distinguish answers of different analytical quality.\n"
        )

        write_section(
            report,
            "1. Criterion Independence Experiment",
            summarize_criterion_independence(independence),
        )

        write_section(
            report,
            "2. Repeatability Experiment",
            summarize_repeatability(repeatability),
        )

        write_section(
            report,
            "3. Answer Quality Experiment",
            summarize_answer_quality(quality),
        )

        write_section(
            report,
            "4. Interpretation and Limitations",
            (
                "These results are preliminary and depend on the supplied "
                "CSV files. A single evaluator may exhibit judgment "
                "variation across runs. Criterion differentiation does "
                "not establish that the rubric is valid or that scores "
                "are accurate. Human evaluation, a larger test set, and "
                "additional repeated runs are needed. Missing CSV files "
                "are reported as unavailable rather than treated as "
                "successful experiments."
            ),
        )

        write_section(
            report,
            "5. Conclusion",
            (
                "The experiments provide initial evidence about how the "
                "framework scores answers, distinguishes analytical "
                "dimensions, and repeats judgments. Further validation "
                "is required before making strong claims about reliability "
                "or analytical-depth measurement."
            ),
        )

    print("\nReport generated successfully.")
    print(f"Location: {output_path}")
    print("\nCSV files found:")
    print(f"Criterion independence: {len(independence)} rows")
    print(f"Repeatability: {len(repeatability)} rows")
    print(f"Answer quality: {len(quality)} rows")
    print("\nExisting database and evaluation code were not modified.")


if __name__ == "__main__":
    main()
