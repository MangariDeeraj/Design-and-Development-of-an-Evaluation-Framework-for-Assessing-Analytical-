
print("TEST FILE STARTED")

from pdf_service import (
    extract_text_from_pdf,
    get_pdf_text_info,
    select_relevant_sections
)

print("IMPORTS SUCCESSFUL")

text = extract_text_from_pdf("uploads/31.pdf")
print("PDF EXTRACTION SUCCESSFUL")
print("Extracted characters:", len(text))

info = get_pdf_text_info(text)
print("PDF INFORMATION:", info)

question = "How does renewable energy help reduce climate change?"

selected = select_relevant_sections(text, question, max_chars=18000)
print("SELECTED CHARACTERS:", len(selected))
print("PREVIEW:", " ".join(selected.split())[:500])

print("TEST COMPLETED")
