
RUBRIC = {
    "understanding": {
        "name": "Understanding",
        "description": (
            "Measures how accurately the answer addresses the research "
            "question and interprets the source information."
        )
    },
    "reasoning": {
        "name": "Reasoning",
        "description": (
            "Measures the quality of explanations about causes, effects, "
            "relationships, and why or how findings occur."
        )
    },
    "evidence": {
        "name": "Evidence Integration",
        "description": (
            "Measures how well claims and conclusions are supported by "
            "evidence from the provided research papers."
        )
    },
    "comparison": {
        "name": "Comparison",
        "description": (
            "Measures meaningful comparison of study methods, populations, "
            "findings, and results."
        )
    },
    "synthesis": {
        "name": "Synthesis",
        "description": (
            "Measures how effectively information from multiple sources "
            "is integrated into a coherent conclusion."
        )
    },
    "critical_analysis": {
        "name": "Critical Analysis",
        "description": (
            "Measures identification and evaluation of limitations, "
            "contradictions, assumptions, strengths, and weaknesses."
        )
    },
    "research_gap": {
        "name": "Research Gap",
        "description": (
            "Measures whether the answer identifies important unanswered "
            "questions or limitations in existing research."
        )
    },
    "insight": {
        "name": "Research Insight",
        "description": (
            "Measures whether the answer develops justified conclusions "
            "beyond simple summarization."
        )
    }
}


SCORE_LEVELS = {
    1: "Very Low",
    2: "Low",
    3: "Moderate",
    4: "High",
    5: "Very High"
}


SCORING_GUIDE = {
    1: (
        "Very Low: The criterion is absent, seriously flawed, "
        "or unsupported."
    ),
    2: (
        "Low: The criterion is addressed minimally, "
        "with major weaknesses."
    ),
    3: (
        "Moderate: The criterion is addressed adequately "
        "but lacks depth or detail."
    ),
    4: (
        "High: The criterion is addressed well with clear, "
        "relevant analysis."
    ),
    5: (
        "Very High: The criterion is addressed thoroughly, "
        "precisely, and convincingly."
    )
}


MAX_SCORE_PER_CRITERION = 5

EXPECTED_CRITERIA = tuple(RUBRIC.keys())

MAX_TOTAL_SCORE = len(EXPECTED_CRITERIA) * MAX_SCORE_PER_CRITERION


def calculate_score(scores):
    """
    Validate the eight criterion scores and calculate the
    overall Analytical Depth Score.

    Each criterion must have an integer score from 1 to 5.

    Returns:
        tuple: (total_score, maximum_score, percentage)
    """

    if not isinstance(scores, dict):
        raise TypeError("Scores must be provided as a dictionary.")

    missing = set(EXPECTED_CRITERIA) - set(scores.keys())
    extra = set(scores.keys()) - set(EXPECTED_CRITERIA)

    if missing:
        raise ValueError(
            f"Missing scoring criteria: {sorted(missing)}"
        )

    if extra:
        raise ValueError(
            f"Unexpected scoring criteria: {sorted(extra)}"
        )

    for criterion in EXPECTED_CRITERIA:
        score = scores[criterion]

        if isinstance(score, bool) or not isinstance(score, int):
            raise TypeError(
                f"Score for '{criterion}' must be an integer."
            )

        if not 1 <= score <= MAX_SCORE_PER_CRITERION:
            raise ValueError(
                f"Score for '{criterion}' must be between 1 and 5."
            )

    total_score = sum(scores.values())
    maximum_score = MAX_TOTAL_SCORE

    percentage = round(
        (total_score / maximum_score) * 100,
        2
    )

    return total_score, maximum_score, percentage
