from pathlib import Path
import sys

from pypdf import PdfReader


sys.stdout.reconfigure(encoding="utf-8")
project_root = Path(__file__).resolve().parents[2]
pdf_dir = project_root / "data/raw/pdfs"

for pdf_path in sorted(pdf_dir.glob("*.pdf")):
    reader = PdfReader(pdf_path)
    print(f"PDF: {pdf_path.name}")
    print(f"Pages: {len(reader.pages)}")

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        print(f"Page {page_number}: {len(text)} characters")
        print(text[:300].replace("\n", " "))
    print()
