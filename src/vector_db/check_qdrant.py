"""Check the connection to the local Qdrant server."""

from qdrant_client import QdrantClient


QDRANT_URL = "http://127.0.0.1:6333"


def main() -> None:
    client = QdrantClient(url=QDRANT_URL)
    collections = client.get_collections().collections

    print(f"Connected to Qdrant at {QDRANT_URL}")
    if not collections:
        print("No collections found.")
        return

    print("Collections:")
    for collection in collections:
        print(f"- {collection.name}")


if __name__ == "__main__":
    main()
