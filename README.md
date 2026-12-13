# PDF scripts

## Start Qdrant

With Docker Desktop running, start Qdrant from the project root:

```powershell
docker compose up -d
```

Open `http://127.0.0.1:6333/dashboard`. Qdrant stores its data in the named
`qdrant_storage` Docker volume, so it remains available after a restart.
On a fresh setup, run the upload command below to add the PDF chunks.
If an older Qdrant container is already using port 6333, stop it first.

## Run the scripts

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

# Search the uploaded chunks using dense vectors.
.\.venv\Scripts\python.exe -m src.retrieval.search_dense "What are the admission eligibility requirements?" --limit 3
```

## Verify HNSW search

With Qdrant running, check the HNSW search count for the MAJU collection:

```powershell
.\.venv\Scripts\python.exe -c "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:6333/telemetry?details_level=5'))['result']; c=next(x for x in d['collections']['collections'] if x['id']=='maju_chunks_bge_small_v1'); print('HNSW searches:', sum(v.get('unfiltered_hnsw',{}).get('count',0) for s in c['shards'][0]['local']['segments'] for v in s['vector_index_searches']))"
```

Run the dense search command above, then run this count command again. If the
count increases by one, Qdrant used HNSW for that search. Avoid other searches
between the two checks.

To view the 218 chunk points in Qdrant's Graph tab, open the
`maju_chunks_bge_small_v1` collection and enter:

```json
{
  "sample": 218,
  "limit": 5,
  "tree": false
}
```
