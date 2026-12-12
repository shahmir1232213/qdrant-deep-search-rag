"""Turn the fixed-layout PDF tables into source-linked rows and prose."""

import json
import re
from dataclasses import dataclass

from src.paths import PAGES_FILE, STRUCTURED_PAGES_FILE


@dataclass(frozen=True)
class TableSpec:
    header: str
    rows: int
    section: str


# The expected row counts come from checking each table against the PDFs.
TABLES: dict[str, list[list[TableSpec]]] = {
    "MAJU_Admissions_and_Financial_Aid.pdf": [
        [TableSpec("Stage", 6, "Spring 2027 schedule")],
        [
            TableSpec("Spring 2027 programs", 3, "Undergraduate eligibility after Intermediate"),
            TableSpec("Two-year programs", 3, "Entry after 14 years of education"),
            TableSpec("Programs", 4, "Graduate and doctoral eligibility"),
        ],
        [
            TableSpec("Programs", 1, "Graduate and doctoral eligibility"),
            TableSpec("Level", 3, "How MAJU prepares the merit list"),
            TableSpec("Item", 4, "Spring 2027 tuition and one-time fees"),
            TableSpec("Entry result or distinction", 0, "Undergraduate merit scholarships"),
        ],
        [
            TableSpec("Entry result or distinction", 4, "Undergraduate merit scholarships"),
            TableSpec("Award", 7, "Financial aid and other undergraduate awards"),
            TableSpec("Award", 1, "Graduate and PhD scholarships"),
        ],
        [TableSpec("Award", 3, "Graduate and PhD scholarships")],
    ],
    "MAJU_Faculty_and_Department_Directory.pdf": [
        [TableSpec("Published name", 9, "Faculty of Computing")],
        [TableSpec("Published name", 50, "Faculty of Computing")],
        [
            TableSpec("Published name", 13, "Faculty of Computing"),
            TableSpec("Published name", 24, "Faculty of Business Administration"),
        ],
        [
            TableSpec("Published name", 1, "Faculty of Business Administration"),
            TableSpec("Published name", 8, "Faculty of Engineering"),
            TableSpec("Published name", 16, "Faculty of Social and Basic Sciences"),
        ],
        [
            TableSpec("Published name", 15, "Faculty of Social and Basic Sciences"),
            TableSpec("Published name", 10, "Faculty of Life Sciences"),
        ],
    ],
    "MAJU_High_Achievers_and_Alumni.pdf": [
        [TableSpec("Record", 3, "Published medal and convocation records")],
        [
            TableSpec("Alumnus", 4, "Alumni who studied or built careers abroad"),
            TableSpec("Alumnus", 2, "Alumni working in their field"),
        ],
        [TableSpec("Alumnus", 3, "Alumni working in their field")],
    ],
}


def clean(text: str) -> str:
    text = " ".join(text.split()).replace("", "•")
    text = re.sub(r"(?<=\w)\s*-\s+(?=\w)", "-", text)
    text = re.sub(r"(?<=\w)\s+-(?=\w)", "-", text)
    text = re.sub(r"(?<=\d)\s*–\s*(?=\d)", "–", text)
    for broken, fixed in {
        "undergr aduate": "undergraduate",
        "staff rost er": "staff roster",
        "fie lds": "fields",
    }.items():
        text = text.replace(broken, fixed)
    return text


def header_columns(line: str) -> tuple[list[str], list[int]]:
    labels = re.split(r" {3,}", line.strip())
    if len(labels) not in (2, 3):
        raise ValueError(f"Unexpected table header: {line!r}")
    starts = [line.index(label) for label in labels]
    return labels, starts[1:]


def split_columns(line: str, boundaries: list[int]) -> list[str]:
    starts = [0, *boundaries]
    ends = [*boundaries, None]
    return [clean(line[start:end]) for start, end in zip(starts, ends)]


def incomplete_first_cell(text: str) -> bool:
    return text.endswith((",", " and", " BS"))


def append_parts(row: list[str], parts: list[str]) -> None:
    for index, part in enumerate(parts):
        if part:
            row[index] = clean(f"{row[index]} {part}")


def read_table(lines: list[str], start: int, spec: TableSpec) -> tuple[list[dict], int]:
    labels, boundaries = header_columns(lines[start])
    index = start + 1
    rows: list[list[str]] = []

    # A few column headings wrap onto the next physical line.
    if index < len(lines) and not split_columns(lines[index], boundaries)[0]:
        heading_parts = split_columns(lines[index], boundaries)
        if any(heading_parts[1:]):
            labels = [clean(f"{label} {part}") for label, part in zip(labels, heading_parts)]
            index += 1

    while index < len(lines) and spec.rows:
        line = lines[index]
        if not line.strip():
            if len(rows) == spec.rows:
                break
            index += 1
            continue

        parts = split_columns(line, boundaries)
        has_other_column = any(parts[1:])
        if parts[0] and has_other_column:
            if rows and incomplete_first_cell(rows[-1][0]):
                append_parts(rows[-1], parts)
            elif len(rows) < spec.rows:
                rows.append(parts)
            else:
                break
        elif rows and (not parts[0] or incomplete_first_cell(rows[-1][0])):
            append_parts(rows[-1], parts)
        else:
            break
        index += 1

    if len(rows) != spec.rows:
        raise ValueError(f"{spec.section}: expected {spec.rows} rows, found {len(rows)}")
    records = [
        {"section": spec.section, "fields": dict(zip(labels, row))}
        for row in rows
    ]
    return records, index


def structure_page(lines: list[str], specs: list[TableSpec]) -> tuple[str, list[dict]]:
    prose: list[str] = []
    records: list[dict] = []
    cursor = 0
    for spec in specs:
        try:
            header_index = next(
                index
                for index in range(cursor, len(lines))
                if lines[index].strip().startswith(spec.header)
            )
        except StopIteration as error:
            raise ValueError(f"Missing table header {spec.header!r}") from error
        prose.extend(lines[cursor:header_index])
        if spec.rows == 0:
            # A heading at the foot of a page belongs to the next page's table.
            prose.append(lines[header_index])
            cursor = header_index + 1
            continue
        table_records, cursor = read_table(lines, header_index, spec)
        records.extend(table_records)
    prose.extend(lines[cursor:])
    prose = [
        clean(line)
        for line in prose
        if line.strip() and not line.strip().startswith("MAJU Karachi  |  Public")
    ]
    return "\n".join(prose), records


def main() -> None:
    STRUCTURED_PAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
    extracted_pages = [json.loads(line) for line in PAGES_FILE.open(encoding="utf-8")]
    by_source_and_page = {
        (page["source"], page["page"]): page for page in extracted_pages
    }
    if len(by_source_and_page) != len(extracted_pages):
        raise ValueError("Duplicate source and page in extracted pages")
    page_count = 0
    row_count = 0
    with STRUCTURED_PAGES_FILE.open("w", encoding="utf-8") as output:
        for filename, page_specs in TABLES.items():
            for page_number, specs in enumerate(page_specs, start=1):
                page = by_source_and_page[(filename, page_number)]
                lines = page["column_layout_text"].splitlines()
                prose, table_rows = structure_page(lines, specs)
                record = {
                    "source": filename,
                    "page": page_number,
                    "prose_text": prose,
                    "table_rows": table_rows,
                    "ready_for_chunking": True,
                }
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                page_count += 1
                row_count += len(table_rows)
    if page_count != len(extracted_pages):
        raise ValueError("Some extracted pages were not structured")
    print(f"Saved {page_count} structured pages and {row_count} table rows to {STRUCTURED_PAGES_FILE}")


if __name__ == "__main__":
    main()
