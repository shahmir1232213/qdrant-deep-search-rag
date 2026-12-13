"""Create or verify the Qdrant collection used for MAJU chunks."""

from qdrant_client import QdrantClient, models

from src.ingestion.embeddings import MODEL_NAME, VECTOR_SIZE
from src.vector_db.check_qdrant import QDRANT_URL


COLLECTION_NAME = "maju_chunks_bge_small_v1"


def prepare_collection(client: QdrantClient) -> None:
    """Create the collection once; never replace an existing collection."""
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )
        print(f"Created collection: {COLLECTION_NAME}")
        return

    vectors = client.get_collection(COLLECTION_NAME).config.params.vectors
    if (
        not isinstance(vectors, models.VectorParams)
        or vectors.size != VECTOR_SIZE
        or vectors.distance != models.Distance.COSINE
    ):
        raise ValueError(f"{COLLECTION_NAME} does not match the embedding settings")
    print(f"Collection already has the expected settings: {COLLECTION_NAME}")


def main() -> None:
    client = QdrantClient(url=QDRANT_URL)
    prepare_collection(client)
    count = client.count(collection_name=COLLECTION_NAME, exact=True).count
    print(f"Model: {MODEL_NAME} | vector size: {VECTOR_SIZE} | stored points: {count}")


if __name__ == "__main__":
    main()
