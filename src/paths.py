from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = PROJECT_ROOT / "data/raw/pdfs"
PROCESSED_DIR = PROJECT_ROOT / "data/processed"
PAGES_FILE = PROCESSED_DIR / "pages.jsonl"
STRUCTURED_PAGES_FILE = PROCESSED_DIR / "structured_pages.jsonl"
CHUNKS_FILE = PROCESSED_DIR / "chunks.jsonl"
