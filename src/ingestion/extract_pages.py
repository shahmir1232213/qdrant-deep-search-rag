"""Preserve PDF page layout and collect unverified table candidates."""

import json

import pdfplumber
from pypdf import PdfReader

from src.paths import PDF_DIR, PAGES_FILE


def clean_cell(cell: str | None) -> str:
    return " ".join((cell or "").split())


def table_candidate(table, number: int) -> dict:
    rows = [[clean_cell(cell) for cell in row] for row in table.extract()]
    rows = [row for row in rows if any(row)]
    return {
        "number": number,
        "bbox": [round(value, 2) for value in table.bbox],
        "rows": rows,
        "review_required": True,
    }


def remove_nested_tables(tables) -> list:
    """Discard a small detection fully contained in a larger detection."""
    def area(table) -> float:
        left, top, right, bottom = table.bbox
        return (right - left) * (bottom - top)

    kept = []
    for table in sorted(tables, key=area, reverse=True):
        left, top, right, bottom = table.bbox
        if any(
            outer.bbox[0] <= left
            and outer.bbox[1] <= top
            and outer.bbox[2] >= right
            and outer.bbox[3] >= bottom
            for outer in kept
        ):
            continue
        kept.append(table)
    return sorted(kept, key=lambda table: (table.bbox[1], table.bbox[0]))


def layout_text(page) -> str:
    """Keep visible column spacing while removing blanks and repeated footers."""
    text = page.extract_text(layout=True) or ""
    return "\n".join(
        line.rstrip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("MAJU Karachi | Public")
    )


def main() -> None:
    pdf_paths = sorted(PDF_DIR.glob("*.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No PDF files found in {PDF_DIR}")

    PAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
    page_count = 0
    table_count = 0

    with PAGES_FILE.open("w", encoding="utf-8") as output:
        for pdf_path in pdf_paths:
            reader = PdfReader(pdf_path)
            with pdfplumber.open(pdf_path) as pdf:
                if len(reader.pages) != len(pdf.pages):
                    raise ValueError(f"Page count mismatch in {pdf_path.name}")
                for page_number, page in enumerate(pdf.pages, start=1):
                    tables = remove_nested_tables(page.find_tables())
                    candidates = [
                        table_candidate(table, number)
                        for number, table in enumerate(tables, start=1)
                    ]
                    record = {
                        "source": pdf_path.name,
                        "page": page_number,
                        "raw_text": page.extract_text() or "",
                        "layout_text": layout_text(page),
                        "column_layout_text": reader.pages[page_number - 1].extract_text(
                            extraction_mode="layout"
                        ),
                        "table_candidates": candidates,
                        "ready_for_chunking": not candidates,
                    }
                    output.write(json.dumps(record, ensure_ascii=False) + "\n")
                    page_count += 1
                    table_count += len(candidates)

    print(f"Saved {page_count} pages and {table_count} table candidates to {PAGES_FILE}")
    print("Pages with table candidates are marked not ready for chunking.")


if __name__ == "__main__":
    main()
