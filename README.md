# PDF scripts

Run these commands from the project root:

```powershell
# Check that the PDFs contain readable text.
.\.venv\Scripts\python.exe -m src.ingestion.extraction.inspect_pdf

# Extract PDF pages into data/processed/pages.jsonl.
.\.venv\Scripts\python.exe -m src.ingestion.extraction.extract_pages

# Clean and structure the extracted pages into data/processed/structured_pages.jsonl.
.\.venv\Scripts\python.exe -m src.ingestion.cleaning.structure_pages
```
