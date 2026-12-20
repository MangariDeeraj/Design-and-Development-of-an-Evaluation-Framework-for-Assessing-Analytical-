
from evaluation_service import evaluate_all_answers

question = (
    "Do two scientific studies that report different results "
    "necessarily contradict each other?"
)

answers = {
    "Strong Answer": """
    Not necessarily. Differences may result from study design,
    participant characteristics, intervention dosage, outcome
    measures, or follow-up duration. We should compare these
    factors and examine study quality and uncertainty before
    deciding whether findings conflict. If studies examine
    different populations or conditions, both results may be
    valid in their respective contexts. More evidence may be
    needed if important differences remain unexplained.
    """,

    "Weak Answer": """
    The studies are different. One is right and the other is
    wrong. We should choose the study that gives the best result.
    """,

    "Unsupported Answer": """
    Both studies prove the intervention works for everyone.
    The results are 100% accurate. There are no risks or
    limitations. All scientists agree with this conclusion.
    """
}

print("\n===== EVALUATOR VALIDATION TEST =====")

results = evaluate_all_answers(
    question=question,
    answers=answers,
    papers=""
)

for name, criteria in results.items():
    total = sum(item["score"] for item in criteria.values())
    maximum = len(criteria) * 5
    percentage = total / maximum * 100

    print(f"\n{name}")
    print(f"Score: {total}/{maximum} ({percentage:.1f}%)")

    for criterion, item in criteria.items():
        print(
            f"  {criterion}: {item['score']}/5 "
            f"- {item['reason']}"
        )
