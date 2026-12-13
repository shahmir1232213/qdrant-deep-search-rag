"""Find PDF chunks similar to a question using Qdrant dense search."""

import argparse

from qdrant_client import QdrantClient, models

from src.ingestion.embeddings import embed_question
from src.vector_db.check_qdrant import QDRANT_URL
from src.vector_db.prepare_collection import COLLECTION_NAME


def search_dense(question: str, limit: int = 5) -> list[models.ScoredPoint]:
    """Embed a question and return its closest stored chunks."""
    if limit < 1:
        raise ValueError("Limit must be at least 1")

    vector = embed_question(question)
    client = QdrantClient(url=QDRANT_URL, timeout=30)
    response = client.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        search_params=models.SearchParams(exact=False),
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )
    return response.points


def main() -> None:
    parser = argparse.ArgumentParser(description="Search PDF chunks by meaning")
    parser.add_argument("question", help="Question to search for")
    parser.add_argument("--limit", type=int, default=5, help="Number of chunks to show")
    args = parser.parse_args()

    if not args.question.strip():
        parser.error("question cannot be empty")
    if args.limit < 1:
        parser.error("--limit must be at least 1")

    results = search_dense(args.question, args.limit)
    if not results:
        print("No matching chunks found.")
        return

    for rank, point in enumerate(results, start=1):
        payload = point.payload or {}
        print(f"{rank}. Score: {point.score:.4f}")
        print(f"   Source: {payload.get('source', 'unknown')} | Page: {payload.get('page', 'unknown')}")
        print(f"   Section: {payload.get('section', 'unknown')}")
        print(f"   Text: {payload.get('text', '')}")
        print()


if __name__ == "__main__":
    main()
