"""Create source-linked, meaning-based chunks from structured PDF pages."""

import json
import re
import uuid

from src.ingestion.cleaning.structure_pages import TABLES
from src.paths import CHUNKS_FILE, STRUCTURED_PAGES_FILE


MAX_PROSE_WORDS = 220  # A soft limit; section and sentence boundaries come first.

OTHER_HEADINGS = {
    "MAJU Admissions and Financial Aid",
    "About MAJU",
    "Application process",
    "Key admission dates",
    "Spring 2027 program eligibility",
    "Faculties, departments and staff",
    "Coverage",
    "How to read the staff listings",
    "MAJU High Achievers and Alumni",
    "Gold, silver and bronze medal policy",
}
ALL_HEADINGS = OTHER_HEADINGS | {
    spec.section for pages in TABLES.values() for specs in pages for spec in specs
}
SOURCE_NOTE_PREFIXES = (
    "About MAJU •",
    "Apply online •",
    "Merit list preparation •",
    "Scholarship policy and application forms •",
    "MAJU Student Handbook and Medal Award Policy •",
    "MAJU Alumni Council •",
    "Dr. Kara’s MAJU profile •",
    "Official MAJU Alumni Council profiles",
    "MAJU homepage and academic navigation",
    "MAJU Faculty Handbook v2.0",
    "Official fee structure",
)


def text_sections(page: dict) -> list[tuple[str, str]]:
    """Group prose under its topic headings, preserving page boundaries."""
    current_heading = page["table_rows"][0]["section"] if page["table_rows"] else "Overview"
    lines: list[str] = []
    sections: list[tuple[str, str]] = []

    def flush() -> None:
        if lines:
            sections.append((current_heading, " ".join(lines)))
            lines.clear()

    for line in page["prose_text"].splitlines():
        line = line.strip()
        if not line:
            continue
        if line == "FAQ":
            continue
        if line in ALL_HEADINGS:
            flush()
            current_heading = line
        elif line.startswith("Entry result or distinction") and "Tuition waiver" in line:
            # This repeated table header sits alone at the bottom of page 3.
            continue
        elif "https://" in line:
            # A source link is not a standalone answerable fact.
            continue
        elif line.startswith(SOURCE_NOTE_PREFIXES):
            continue
        else:
            lines.append(line)
    flush()
    return sections


def split_long_section(text: str) -> list[str]:
    """Keep short sections whole; split long ones at sentence boundaries."""
    if len(text.split()) <= MAX_PROSE_WORDS:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
    chunks: list[str] = []
    current: list[str] = []
    word_count = 0
    for sentence in sentences:
        words = sentence.split()
        if current and word_count + len(words) > MAX_PROSE_WORDS:
            chunks.append(" ".join(current))
            current = []
            word_count = 0
        current.append(sentence)
        word_count += len(words)
    if current:
        chunks.append(" ".join(current))
    return chunks


def make_chunk(page: dict, kind: str, section: str, number: int, text: str) -> dict:
    identity = f"{page['source']}|{page['page']}|{kind}|{section}|{number}"
    return {
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, identity)),
        "source": page["source"],
        "page": page["page"],
        "type": kind,
        "section": section,
        "text": text,
    }


def chunks_from_page(page: dict) -> list[dict]:
    if not page.get("ready_for_chunking"):
        raise ValueError(f"Page is not ready: {page['source']} page {page['page']}")

    chunks: list[dict] = []
    prose_number = 0
    for section, text in text_sections(page):
        if section in {"MAJU Admissions and Financial Aid", "MAJU High Achievers and Alumni"} and len(text.split()) < 30:
            continue
        for part in split_long_section(text):
            prose_number += 1
            chunks.append(make_chunk(page, "prose", section, prose_number, f"{section}. {part}"))

    for number, row in enumerate(page["table_rows"], start=1):
        fields = ". ".join(
            f"{label}: {value.rstrip(' .')}" for label, value in row["fields"].items()
        )
        text = f"{row['section']}. {fields}."
        chunks.append(make_chunk(page, "table_row", row["section"], number, text))
    return chunks


def main() -> None:
    pages = [json.loads(line) for line in STRUCTURED_PAGES_FILE.open(encoding="utf-8")]
    chunks = [chunk for page in pages for chunk in chunks_from_page(page)]
    ids = [chunk["id"] for chunk in chunks]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs")
    table_rows = sum(len(page["table_rows"]) for page in pages)
    if sum(chunk["type"] == "table_row" for chunk in chunks) != table_rows:
        raise ValueError("A table row was lost during chunking")

    CHUNKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with CHUNKS_FILE.open("w", encoding="utf-8") as output:
        for chunk in chunks:
            output.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    print(f"Saved {len(chunks)} chunks ({table_rows} table rows) to {CHUNKS_FILE}")


if __name__ == "__main__":
    main()
