"""Create or verify the Qdrant collection used for MAJU chunks."""

from qdrant_client import QdrantClient, models

from src.ingestion.embeddings import MODEL_NAME, VECTOR_SIZE
from src.vector_db.check_qdrant import QDRANT_URL


COLLECTION_NAME = "maju_chunks_bge_small_v1"
INDEXING_THRESHOLD_KB = 1
FULL_SCAN_THRESHOLD_KB = 10


def prepare_collection(client: QdrantClient) -> None:
    """Create the collection once; never replace an existing collection."""
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
            optimizers_config=models.OptimizersConfigDiff(
                indexing_threshold=INDEXING_THRESHOLD_KB,
            ),
            hnsw_config=models.HnswConfigDiff(
                full_scan_threshold=FULL_SCAN_THRESHOLD_KB,
            ),
        )
        print(f"Created collection: {COLLECTION_NAME}")
        return

    collection = client.get_collection(COLLECTION_NAME)
    vectors = collection.config.params.vectors
    if (
        not isinstance(vectors, models.VectorParams)
        or vectors.size != VECTOR_SIZE
        or vectors.distance != models.Distance.COSINE
    ):
        raise ValueError(f"{COLLECTION_NAME} does not match the embedding settings")
    if (
        collection.config.optimizer_config.indexing_threshold != INDEXING_THRESHOLD_KB
        or collection.config.hnsw_config.full_scan_threshold != FULL_SCAN_THRESHOLD_KB
    ):
        client.update_collection(
            collection_name=COLLECTION_NAME,
            optimizers_config=models.OptimizersConfigDiff(
                indexing_threshold=INDEXING_THRESHOLD_KB,
            ),
            hnsw_config=models.HnswConfigDiff(
                full_scan_threshold=FULL_SCAN_THRESHOLD_KB,
            ),
        )
        print(f"Enabled HNSW indexing for the small collection: {COLLECTION_NAME}")
    else:
        print(f"Collection already has the expected settings: {COLLECTION_NAME}")


def main() -> None:
    client = QdrantClient(url=QDRANT_URL)
    prepare_collection(client)
    count = client.count(collection_name=COLLECTION_NAME, exact=True).count
    print(f"Model: {MODEL_NAME} | vector size: {VECTOR_SIZE} | stored points: {count}")
    collection = client.get_collection(COLLECTION_NAME)
    print(
        f"Indexed vectors: {collection.indexed_vectors_count} | "
        f"collection status: {collection.status}"
    )


if __name__ == "__main__":
    main()
