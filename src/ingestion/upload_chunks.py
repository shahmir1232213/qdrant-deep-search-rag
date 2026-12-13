"""Embed prepared chunks and upload them to the local Qdrant collection."""

import json
import uuid

from qdrant_client import QdrantClient, models

from src.ingestion.embeddings import MODEL_NAME, embed_chunks
from src.paths import CHUNKS_FILE
from src.vector_db.check_qdrant import QDRANT_URL
from src.vector_db.prepare_collection import COLLECTION_NAME, prepare_collection


BATCH_SIZE = 32
REQUIRED_FIELDS = {"id", "text", "source", "page", "section", "type"}


def load_chunks() -> list[dict]:
    """Read chunks and reject missing text, metadata, or duplicate IDs."""
    chunks = [json.loads(line) for line in CHUNKS_FILE.open(encoding="utf-8")]
    if not chunks:
        raise ValueError(f"No chunks found in {CHUNKS_FILE}")

    ids = []
    for chunk in chunks:
        missing = REQUIRED_FIELDS - chunk.keys()
        if missing:
            raise ValueError(f"Chunk is missing fields: {sorted(missing)}")
        if not chunk["text"].strip():
            raise ValueError(f"Chunk {chunk['id']} has empty text")
        ids.append(uuid.UUID(chunk["id"]))
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate chunk IDs")
    return chunks


def upload_batch(client: QdrantClient, batch: list[dict]) -> None:
    """Keep each embedding paired with its own chunk payload."""
    vectors = embed_chunks([chunk["text"] for chunk in batch])
    points = [
        models.PointStruct(
            id=chunk["id"],
            vector=vector,
            payload={
                "text": chunk["text"],
                "source": chunk["source"],
                "page": chunk["page"],
                "section": chunk["section"],
                "type": chunk["type"],
                "embedding_model": MODEL_NAME,
            },
        )
        for chunk, vector in zip(batch, vectors)
    ]
    client.upsert(collection_name=COLLECTION_NAME, points=points, wait=True)


def main() -> None:
    chunks = load_chunks()
    client = QdrantClient(url=QDRANT_URL, timeout=30)
    prepare_collection(client)

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        upload_batch(client, batch)
        print(f"Uploaded {start + len(batch)}/{len(chunks)} chunks", flush=True)

    stored = client.count(collection_name=COLLECTION_NAME, exact=True).count
    if stored != len(chunks):
        raise ValueError(f"Expected {len(chunks)} Qdrant points, found {stored}")

    sample = client.retrieve(
        collection_name=COLLECTION_NAME,
        ids=[chunks[0]["id"]],
        with_payload=True,
    )
    if len(sample) != 1 or sample[0].payload["text"] != chunks[0]["text"]:
        raise ValueError("Stored sample does not match its source chunk")
    print(f"Verified {stored} points and one matching payload in {COLLECTION_NAME}")


if __name__ == "__main__":
    main()
