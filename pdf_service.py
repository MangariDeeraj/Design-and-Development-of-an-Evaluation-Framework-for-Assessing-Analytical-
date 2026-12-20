
import re
from collections import Counter
from pypdf import PdfReader


PAGE_MARKER = re.compile(r"(?=--- Page \d+ ---)")

STOP_WORDS = {
    "the", "and", "for", "that", "with", "from", "this",
    "how", "can", "are", "was", "were", "into", "their",
    "they", "what", "when", "while", "about", "should",
    "could", "would", "which", "using", "between", "both",
    "also", "than", "your", "have", "has", "had", "will",
    "its", "not", "but", "all", "any", "our", "you",
    "does", "help", "reduce", "climate", "change",
}


def extract_text_from_pdf(pdf_path):
    """Extract readable PDF text while preserving page numbers."""
    reader = PdfReader(pdf_path)
    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()

        if page_text:
            # Keep the original PDF page number with the extracted text.
            pages.append(f"--- Page {page_number} ---\n{page_text}")

    text = "\n\n".join(pages).strip()

    if not text:
        raise ValueError(
            "No readable text was extracted from this PDF. "
            "It may be scanned or image-based."
        )

    # Normalize whitespace without removing page boundaries.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text


def get_pdf_text_info(text):
    """Return basic statistics about extracted PDF text."""
    words = re.findall(r"\b\w+\b", text)

    return {
        "character_count": len(text),
        "word_count": len(words),
        "has_substantial_text": len(words) >= 300,
    }


def tokenize(text):
    """Normalize text into searchable terms."""
    terms = re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]{2,}\b",
        text.lower(),
    )

    return [term for term in terms if term not in STOP_WORDS]


def select_relevant_sections(text, question, max_chars=18000):
    """
    Select relevant pages using keyword coverage and term frequency.

    The original page markers are retained. Selection is heuristic;
    it does not establish semantic relevance or factual correctness.
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    if not isinstance(question, str) or not question.strip():
        return ""

    if max_chars <= 0:
        return ""

    question_terms = set(tokenize(question))

    # Split the extracted document into page blocks.
    page_blocks = PAGE_MARKER.split(text)
    ranked_pages = []

    for original_index, raw_page in enumerate(page_blocks):
        page = raw_page.strip()

        if not page:
            continue

        marker_match = re.match(r"--- Page (\d+) ---", page)

        if not marker_match:
            continue

        page_number = int(marker_match.group(1))
        page_text = page[marker_match.end():].strip()

        if not page_text:
            continue

        page_terms = tokenize(page_text)
        term_counts = Counter(page_terms)
        unique_terms = set(page_terms)
        matched_terms = question_terms & unique_terms

        if question_terms:
            coverage = len(matched_terms) / len(question_terms)
            frequency_score = sum(
                min(term_counts[term], 3)
                for term in matched_terms
            )
            score = coverage + (0.05 * frequency_score)
        else:
            score = 0.0

        ranked_pages.append({
            "page_number": page_number,
            "original_index": original_index,
            "text": page,
            "score": score,
            "matched_terms": matched_terms,
        })

    if not ranked_pages:
        # No recognized page markers: return a bounded fallback.
        return text[:max_chars]

    if not question_terms:
        # Preserve document order if the question has no searchable terms.
        return "\n\n".join(
            page["text"] for page in ranked_pages
        )[:max_chars]

    matching_pages = [
        page for page in ranked_pages
        if page["matched_terms"]
    ]

    if not matching_pages:
        return text[:max_chars]

    # Prefer pages that cover question terms, then higher relevance scores.
    matching_pages.sort(
        key=lambda item: (
            -item["score"],
            item["page_number"],
        )
    )

    selected = []
    selected_indices = set()
    covered_terms = set()
    used_chars = 0

    # First, select pages that add new question terms.
    while True:
        candidates = [
            page for page in matching_pages
            if page["original_index"] not in selected_indices
        ]

        if not candidates:
            break

        best = max(
            candidates,
            key=lambda item: (
                len(item["matched_terms"] - covered_terms),
                item["score"],
                -item["page_number"],
            ),
        )

        selected_indices.add(best["original_index"])

        separator_length = 2 if selected else 0
        extra_chars = len(best["text"]) + separator_length

        # Skip an oversized page rather than exceeding the character limit.
        if used_chars + extra_chars > max_chars:
            continue

        selected.append(best)
        covered_terms.update(best["matched_terms"])
        used_chars += extra_chars

        if covered_terms >= question_terms:
            break

    # Fill remaining space with other high-scoring pages.
    for page in matching_pages:
        if page["original_index"] in selected_indices:
            continue

        extra_chars = len(page["text"]) + (2 if selected else 0)

        if used_chars + extra_chars <= max_chars:
            selected.append(page)
            selected_indices.add(page["original_index"])
            used_chars += extra_chars

    # Return selected pages in their original PDF order.
    selected.sort(key=lambda item: item["original_index"])
    result = "\n\n".join(page["text"] for page in selected)

    if not result:
        # If no complete page fits, return a bounded document excerpt.
        return text[:max_chars]

    return result
