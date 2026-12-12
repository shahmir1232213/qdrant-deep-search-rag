"""Extract page text and table candidates for review before chunking."""

import json

import pdfplumber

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


def body_without_tables(page, tables) -> str:
    # Keep full page text separately for auditing. Exclude detected table text here.
    def outside_every_table(obj):
        if obj.get("object_type") != "char":
            return True
        x0, top, x1, bottom = obj["x0"], obj["top"], obj["x1"], obj["bottom"]
        return all(
            x1 <= left or x0 >= right or bottom <= table_top or top >= table_bottom
            for left, table_top, right, table_bottom in (table.bbox for table in tables)
        )

    return page.filter(outside_every_table).extract_text() or ""


def main() -> None:
    pdf_paths = sorted(PDF_DIR.glob("*.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No PDF files found in {PDF_DIR}")

    PAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
    page_count = 0
    table_count = 0

    with PAGES_FILE.open("w", encoding="utf-8") as output:
        for pdf_path in pdf_paths:
            with pdfplumber.open(pdf_path) as pdf:
                for page_number, page in enumerate(pdf.pages, start=1):
                    tables = page.find_tables()
                    candidates = [
                        table_candidate(table, number)
                        for number, table in enumerate(tables, start=1)
                    ]
                    record = {
                        "source": pdf_path.name,
                        "page": page_number,
                        "raw_text": page.extract_text() or "",
                        "body_text": body_without_tables(page, tables),
                        "tables": candidates,
                    }
                    output.write(json.dumps(record, ensure_ascii=False) + "\n")
                    page_count += 1
                    table_count += len(candidates)

    print(f"Saved {page_count} pages and {table_count} table candidates to {PAGES_FILE}")
    print("Table candidates require review before indexing.")


if __name__ == "__main__":
    main()
