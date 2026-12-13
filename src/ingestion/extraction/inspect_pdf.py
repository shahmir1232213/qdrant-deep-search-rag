
import sys

from pypdf import PdfReader

from src.paths import PDF_DIR


sys.stdout.reconfigure(encoding="utf-8")

for pdf_path in sorted(PDF_DIR.glob("*.pdf")):
    reader = PdfReader(pdf_path)
    print(f"PDF: {pdf_path.name}")
    print(f"Pages: {len(reader.pages)}")

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        print(f"Page {page_number}: {len(text)} characters")
        print(text[:300].replace("\n", " "))
    print()
