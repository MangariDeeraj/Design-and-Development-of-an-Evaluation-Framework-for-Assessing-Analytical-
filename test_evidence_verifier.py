
from evidence_verifier import verify_claims

research_text = """
--- Page 69 ---
From 2010 to 2019, the unit cost of solar energy fell by 85%.
The cost of wind energy fell by 55% during the same period.

--- Page 70 ---
Climate policies can support renewable energy deployment.
"""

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
        print("Page:", page["page_number"])
        print("Keyword coverage:", page["coverage"])
        print("Number coverage:", page["number_coverage"])
        print("Matched numbers:", page["matched_numbers"])
        print("Missing numbers:", page["missing_numbers"])
        print("Excerpt:", page["excerpt"])
