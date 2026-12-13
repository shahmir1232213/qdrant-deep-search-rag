"""Create dense vectors for chunks and questions using one local model."""

from functools import lru_cache

from fastembed import TextEmbedding

from src.paths import PROJECT_ROOT


MODEL_NAME = "BAAI/bge-small-en-v1.5"
VECTOR_SIZE = 384
MODEL_CACHE = PROJECT_ROOT / ".cache" / "fastembed"


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    """Load the model once per Python process, using a local cache."""
    MODEL_CACHE.mkdir(parents=True, exist_ok=True)
    return TextEmbedding(model_name=MODEL_NAME, cache_dir=str(MODEL_CACHE))


def _as_vector(embedding) -> list[float]:
    vector = embedding.tolist()
    if len(vector) != VECTOR_SIZE:
        raise ValueError(f"Expected {VECTOR_SIZE} values, got {len(vector)}")
    return vector


def embed_chunks(texts: list[str]) -> list[list[float]]:
    """Embed chunk texts in their original order."""
    if any(not text.strip() for text in texts):
        raise ValueError("Chunk text cannot be empty")
    if not texts:
        return []

    vectors = [_as_vector(embedding) for embedding in get_model().embed(texts)]
    if len(vectors) != len(texts):
        raise ValueError("Embedding count does not match chunk count")
    return vectors


def embed_question(question: str) -> list[float]:
    """Embed a search question with the same model as the chunks."""
    if not question.strip():
        raise ValueError("Question cannot be empty")
    return _as_vector(next(get_model().query_embed(question)))
