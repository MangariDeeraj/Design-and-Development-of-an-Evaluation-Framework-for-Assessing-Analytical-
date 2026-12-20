
from pdf_service import extract_text_from_pdf

pdf_files = [
    r"C:\Users\admin\OneDrive\Desktop\paper1.pdf",
    r"C:\Users\admin\OneDrive\Desktop\paper2.pdf"
]

for pdf_path in pdf_files:
    try:
        text = extract_text_from_pdf(pdf_path)

        print("\n" + "=" * 50)
        print("PDF:", pdf_path)
        print("Extracted characters:", len(text))
        print("First 300 characters:", text[:300])
        print("Last 200 characters:", text[-200:])

    except Exception as e:
        print(f"Error processing {pdf_path}: {e}")
