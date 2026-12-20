
from pdf_service import extract_text_from_pdf
from evidence_verifier import verify_claims

pdf_path = input("Enter the PDF file path: ").strip().strip('"')

research_text = extract_text_from_pdf(pdf_path)

if not research_text:
    print("No text was extracted from the PDF.")
else:
    print("PDF text extracted successfully.")
    print("Extracted characters:", len(research_text))

    claims = [
        "Solar energy costs fell by 85% from 2010 to 2019.",
        "Wind energy costs fell by 55%.",
        "Ocean temperatures increased by 90%."
    ]

    results = verify_claims(claims, research_text)

    for number, result in enumerate(results, start=1):
        print(f"\nClaim {number}: {result['claim']}")
        print("Status:", result["status"])
        print("Message:", result["message"])

        for page in result["matched_pages"]:
            print(
                f"Page {page['page_number']} "
                f"| Keyword coverage: {page['coverage']} "
                f"| Number coverage: {page['number_coverage']}"
            )
            print("Excerpt:", page["excerpt"][:300])
