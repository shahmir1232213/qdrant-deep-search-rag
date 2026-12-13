# PDF scripts

Run these commands from the project root:

```powershell
# Check that the PDFs contain readable text.
.\.venv\Scripts\python.exe -m src.ingestion.extraction.inspect_pdf

# Extract PDF pages into data/processed/pages.jsonl.
.\.venv\Scripts\python.exe -m src.ingestion.extraction.extract_pages

# Clean and structure the extracted pages into data/processed/structured_pages.jsonl.
.\.venv\Scripts\python.exe -m src.ingestion.cleaning.structure_pages

# Embed and upload the existing chunks to Qdrant.
.\.venv\Scripts\python.exe -m src.ingestion.upload_chunks
```

To view the 218 chunk points in Qdrant's Graph tab, open the
`maju_chunks_bge_small_v1` collection and enter:

```json
{
  "sample": 218,
  "limit": 5,
  "tree": false
}
```
