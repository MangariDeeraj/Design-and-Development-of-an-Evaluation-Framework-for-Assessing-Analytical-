import json
from rubric import RUBRIC, calculate_score


def evaluate_answer(answer):
    """
    Evaluate one AI answer using the analytical-depth rubric.
    """

    text = answer.lower()

    scores = {}

    # -----------------------------
    # 1. Understanding
    # -----------------------------
    understanding_words = [
        "because",
        "however",
        "therefore",
        "compared",
        "difference"
    ]

    understanding_count = sum(
        word in text for word in understanding_words
    )

    if understanding_count >= 4:
        scores["understanding"] = 5
    elif understanding_count >= 3:
        scores["understanding"] = 4
    elif understanding_count >= 2:
        scores["understanding"] = 3
    elif understanding_count >= 1:
        scores["understanding"] = 2
    else:
        scores["understanding"] = 1

    # -----------------------------
    # 2. Reasoning
    # -----------------------------
    reasoning_words = [
        "because",
        "therefore",
        "this means",
        "as a result",
        "due to",
        "why",
        "reason"
    ]

    reasoning_count = sum(
        word in text for word in reasoning_words
    )

    if reasoning_count >= 5:
        scores["reasoning"] = 5
    elif reasoning_count >= 4:
        scores["reasoning"] = 4
    elif reasoning_count >= 2:
        scores["reasoning"] = 3
    elif reasoning_count >= 1:
        scores["reasoning"] = 2
    else:
        scores["reasoning"] = 1

    # -----------------------------
    # 3. Evidence Integration
    # -----------------------------
    evidence_words = [
        "paper",
        "study",
        "research",
        "dataset",
        "experiment",
        "results",
        "findings"
    ]

    evidence_count = sum(
        word in text for word in evidence_words
    )

    if evidence_count >= 6:
        scores["evidence"] = 5
    elif evidence_count >= 5:
        scores["evidence"] = 4
    elif evidence_count >= 3:
        scores["evidence"] = 3
    elif evidence_count >= 1:
        scores["evidence"] = 2
    else:
        scores["evidence"] = 1

    # -----------------------------
    # 4-8. Prototype scores
    # -----------------------------
    scores["comparison"] = 3
    scores["synthesis"] = 3
    scores["critical_analysis"] = 3
    scores["research_gap"] = 3
    scores["insight"] = 3

    total, maximum, percentage = calculate_score(scores)

    return {
        "scores": scores,
        "total": total,
        "maximum": maximum,
        "percentage": round(percentage, 2)
    }


def evaluate_all_answers():
    """
    Load AI 1, AI 2 and AI 3 answers
    from answers.json and evaluate them.
    """

    with open("data/answers.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    question = data["question"]
    ai_answers = data["ai_answers"]

    print("\n")
    print("=" * 60)
    print("AI RESEARCH ASSISTANT EVALUATION")
    print("=" * 60)

    print("\nResearch Question:")
    print(question)

    print("\n" + "=" * 60)

    results = {}

    for ai_name, answer in ai_answers.items():

        result = evaluate_answer(answer)

        results[ai_name] = result

        print(f"\n{ai_name}")
        print("-" * 40)

        print("Answer:")
        print(answer)

        print("\nAnalytical Depth Scores:")

        for criterion, score in result["scores"].items():
            criterion_name = RUBRIC[criterion]["name"]
            print(f"{criterion_name}: {score}/5")

        print("-" * 40)
        print(f"Total Score: {result['total']}/{result['maximum']}")
        print(f"Analytical Depth Score: {result['percentage']}%")

    # -----------------------------
    # Find the best AI
    # -----------------------------
    best_ai = max(
        results,
        key=lambda ai: results[ai]["percentage"]
    )

    print("\n")
    print("=" * 60)
    print("FINAL COMPARISON")
    print("=" * 60)

    for ai_name, result in results.items():
        print(
            f"{ai_name}: "
            f"{result['percentage']}%"
        )

    print("-" * 60)
    print(f"Best Analytical Depth: {best_ai}")
    print("=" * 60)


if __name__ == "__main__":
    evaluate_all_answers()