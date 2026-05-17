import numpy as np
import redis
from redis.commands.search.field import VectorField, TextField
from redis.commands.search.index_definition import IndexDefinition, IndexType
from redis.commands.search.query import Query
from django.conf import settings

_redis = redis.from_url(settings.REDIS_URL)

INDEX_NAME = "sem_cache_idx"
DOC_PREFIX = "doc:"
VECTOR_DIM = 384          # matches all-MiniLM-L6-v2 output size
TOP_K = 1                 # we only want the single closest match


def create_index():
    """
    Create the Redis vector index if it doesn't already exist.
    Call this once at startup (e.g. from AppConfig.ready()).
    """
    try:
        _redis.ft(INDEX_NAME).info()
        return  # already exists
    except Exception:
        pass

    schema = [
        TextField("prompt"),
        VectorField(
            "vector",
            "HNSW",
            {
                "TYPE": "FLOAT32",
                "DIM": VECTOR_DIM,
                "DISTANCE_METRIC": "COSINE",
            },
        ),
    ]
    _redis.ft(INDEX_NAME).create_index(
        schema,
        definition=IndexDefinition(prefix=[DOC_PREFIX], index_type=IndexType.HASH),
    )


def add_to_index(doc_id: str, prompt: str, vector: list[float]) -> None:
    """Store a document in the Redis index."""
    _redis.hset(
        f"{DOC_PREFIX}{doc_id}",
        mapping={
            "prompt": prompt,
            "vector": np.array(vector, dtype=np.float32).tobytes(),
        },
    )


def find_nearest(vector: list[float], threshold: float) -> dict | None:
    """
    Query Redis for the nearest vector.
    Returns {"doc_id": "...", "score": 0.93} or None.
    """
    query_bytes = np.array(vector, dtype=np.float32).tobytes()

    q = (
        Query(f"*=>[KNN {TOP_K} @vector $vec AS score]")
        .sort_by("score")
        .return_fields("score", "prompt")
        .dialect(2)
    )
    results = _redis.ft(INDEX_NAME).search(q, query_params={"vec": query_bytes})

    if not results.docs:
        return None

    doc = results.docs[0]
    # Redis returns cosine *distance* (0=identical), convert to similarity
    similarity = 1.0 - float(doc.score)

    if similarity < threshold:
        return None

    # doc.id is "doc:<doc_id>", strip the prefix
    doc_id = doc.id.removeprefix(DOC_PREFIX)
    return {"doc_id": doc_id, "similarity": similarity}