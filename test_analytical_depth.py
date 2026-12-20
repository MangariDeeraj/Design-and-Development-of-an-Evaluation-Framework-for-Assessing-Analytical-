
from evaluation_service import evaluate_one_answer

QUESTION = (
    "What are the major limitations of Vision Transformers "
    "in medical image classification?"
)

SHALLOW_ANSWER = """
Vision Transformers have several limitations. They require large
datasets and significant computational resources. They may struggle
with limited training data, generalize poorly to new images, and
produce predictions that are difficult to interpret.
"""

ANALYTICAL_ANSWER = """
Vision Transformers face several limitations in medical image
classification.

First, labeled medical images are scarce and expensive to annotate.
This can make training data insufficient, increase overfitting,
and reduce generalization to new patient populations.

Second, standard self-attention becomes computationally expensive
as the number of image tokens increases. High-resolution images
and 3D scans can therefore require substantial memory. Patch-based
processing may also lose fine details needed to detect small lesions.

Third, differences in scanners, imaging protocols, and patient
populations can reduce performance at a new hospital. Attention
maps can help visualize predictions, but they do not automatically
provide reliable clinical explanations.

CNNs can provide useful local feature extraction, while Transformers
can model long-range relationships. Hybrid models may combine these
strengths, but they should be compared using consistent experiments.

Future research should examine data-efficient training, external
validation across hospitals, efficient attention mechanisms, and
clinically meaningful explanations.
"""


def display_evaluation(label, answer):
    print("\n" + "=" * 60)
    print(label)
    print("=" * 60)

    # No research papers are supplied in this controlled test.
    result = evaluate_one_answer(
        question=QUESTION,
        answer=answer,
        papers=""
    )

    total = sum(item["score"] for item in result.values())
    maximum = len(result) * 5
    percentage = round(total / maximum * 100, 2)

    for criterion, item in result.items():
        print(f"\n{criterion.replace('_', ' ').title()}: "
              f"{item['score']}/5")
        print(f"Reason: {item['reason']}")

    print("\n" + "-" * 60)
    print(f"Total: {total}/{maximum}")
    print(f"Percentage: {percentage}%")

    return total, percentage


def main():
    print("GEMINI ANALYTICAL DEPTH CONTROLLED TEST")
    print(f"\nResearch question: {QUESTION}")

    try:
        shallow_total, shallow_percentage = display_evaluation(
            "TEST A: SHALLOW ANSWER",
            SHALLOW_ANSWER
        )

        analytical_total, analytical_percentage = display_evaluation(
            "TEST B: ANALYTICAL ANSWER",
            ANALYTICAL_ANSWER
        )

    except Exception as error:
        print("\nTEST FAILED")
        print(f"Error: {error}")
        print(
            "\nCheck evaluation_service.py, Gemini API configuration, "
            "and the rubric keys."
        )
        return

    print("\n" + "=" * 60)
    print("FINAL COMPARISON")
    print("=" * 60)

    print(f"Shallow:    {shallow_total}/40 ({shallow_percentage}%)")
    print(f"Analytical: {analytical_total}/40 ({analytical_percentage}%)")
    print(f"Difference: {analytical_total - shallow_total:+} points")

    if analytical_total > shallow_total:
        print("\nPASS: The analytical answer scored higher.")
    elif analytical_total == shallow_total:
        print("\nREVIEW: Both answers received the same score.")
    else:
        print("\nREVIEW: The shallow answer scored higher.")

    print(
        "\nThis is one controlled test, not proof of evaluator reliability. "
        "Review the explanations and repeat with additional answer pairs."
    )


if __name__ == "__main__":
    main()
