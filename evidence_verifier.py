
import re

PAGE_PATTERN = re.compile(r"--- Page (\d+) ---")

STOP_WORDS = {
    "the", "and", "for", "that", "with", "from", "this",
    "are", "was", "were", "into", "their", "they", "what",
    "when", "while", "about", "should", "could", "would",
    "which", "using", "between", "both", "also", "than",
    "your", "have", "has", "had", "will", "its", "but",
    "all", "any", "our", "you", "does", "according",
    "fell", "increased", "decreased", "costs", "cost",
    "during", "same", "period"
}


def tokenize(text):
    """Convert text into searchable words."""
    words = re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]{2,}\b",
        text.lower()
    )
    return [word for word in words if word not in STOP_WORDS]


def extract_pages(research_text):
    """Split page-labelled research text into individual pages."""
    if not isinstance(research_text, str):
        return []

    matches = list(PAGE_PATTERN.finditer(research_text))
    pages = []

    for index, match in enumerate(matches):
        start = match.end()
        end = (
            matches[index + 1].start()
            if index + 1 < len(matches)
            else len(research_text)
        )

        page_text = research_text[start:end].strip()

        if page_text:
            pages.append({
                "page_number": int(match.group(1)),
                "text": page_text
            })

    return pages


def extract_numbers(text):
    """Extract numbers, percentages, and years from text."""
    return set(
        re.findall(r"\b\d+(?:\.\d+)?%?", text)
    )


def verify_claim(claim, research_text, top_k=3):
    """
    Find pages that may contain evidence for a claim.

    This method uses keyword and numeric matching.
    It does not prove factual correctness or semantic entailment.
    """
    if not isinstance(claim, str) or not claim.strip():
        return {
            "claim": claim,
            "status": "UNVERIFIED",
            "message": "No claim was provided.",
            "matched_pages": []
        }

    pages = extract_pages(research_text)
    claim_terms = set(tokenize(claim))
    claim_numbers = extract_numbers(claim)

    if not pages:
        return {
            "claim": claim,
            "status": "UNVERIFIED",
            "message": (
                "No page-labelled research text was found. "
                "Check PDF extraction and page markers."
            ),
            "matched_pages": []
        }

    if not claim_terms and not claim_numbers:
        return {
            "claim": claim,
            "status": "UNVERIFIED",
            "message": "The claim contains no searchable terms or numbers.",
            "matched_pages": []
        }

    ranked_pages = []

    for page in pages:
        page_terms = set(tokenize(page["text"]))
        page_numbers = extract_numbers(page["text"])

        matched_terms = claim_terms & page_terms
        matched_numbers = claim_numbers & page_numbers
        missing_numbers = claim_numbers - page_numbers

        coverage = (
            len(matched_terms) / len(claim_terms)
            if claim_terms else 0.0
        )

        number_coverage = (
            len(matched_numbers) / len(claim_numbers)
            if claim_numbers else 0.0
        )

        if claim_terms and claim_numbers:
            score = (0.6 * coverage) + (0.4 * number_coverage)
        elif claim_terms:
            score = coverage
        else:
            score = number_coverage

        # A number counts as relevant only when the page
        # also contains a minimum amount of claim-related text.
        if matched_terms and coverage >= 0.2:
            ranked_pages.append({
                "page_number": page["page_number"],
                "coverage": round(coverage, 3),
                "number_coverage": round(number_coverage, 3),
                "score": round(score, 3),
                "matched_terms": sorted(matched_terms),
                "matched_numbers": sorted(matched_numbers),
                "missing_numbers": sorted(missing_numbers),
                "excerpt": page["text"][:700]
            })

    ranked_pages.sort(
        key=lambda item: (
            -item["score"],
            -item["coverage"],
            item["page_number"]
        )
    )

    candidates = [
        page for page in ranked_pages
        if page["coverage"] >= 0.4
        and (
            not claim_numbers
            or page["number_coverage"] >= 0.5
        )
    ][:max(1, top_k)]

    if not candidates:
        return {
            "claim": claim,
            "status": "UNVERIFIED",
            "message": (
                "No page met the minimum keyword and numeric "
                "matching thresholds. This does not prove the "
                "claim is false."
            ),
            "matched_pages": []
        }

    best = candidates[0]

    if best["coverage"] >= 0.6:
        status = "POTENTIAL_SUPPORT"
        message = (
            "A page has substantial keyword overlap and relevant "
            "numeric matches. Review the excerpt to confirm meaning."
        )
    else:
        status = "PARTIAL_MATCH"
        message = (
            "A page contains some relevant text, but further "
            "checking is needed."
        )

    if best["missing_numbers"]:
        message += (
            " These claim numbers were not found on this page: "
            + ", ".join(sorted(best["missing_numbers"]))
            + "."
        )

    return {
        "claim": claim,
        "status": status,
        "message": message,
        "matched_pages": candidates
    }


def verify_claims(claims, research_text, top_k=3):
    """Verify multiple claims and return one result per claim."""
    return [
        verify_claim(claim, research_text, top_k)
        for claim in claims
    ]
