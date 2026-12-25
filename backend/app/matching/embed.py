"""Local CPU embedding helper using sentence-transformers (all-MiniLM-L6-v2, 384 dims)."""

from functools import lru_cache


@lru_cache(maxsize=1)
def _load_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("all-MiniLM-L6-v2")


def embed_text(text: str) -> list[float]:
    """Return a 384-dimensional normalized embedding vector."""
    model = _load_model()
    vec = model.encode(text, normalize_embeddings=True)
    return [float(x) for x in vec]


def embed_batch(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = _load_model().encode(texts, normalize_embeddings=True, batch_size=16)
    return [[float(x) for x in vector] for vector in vectors]
