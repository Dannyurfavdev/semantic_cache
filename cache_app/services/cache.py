#uses the vector index
import hashlib
from django.conf import settings
from django.utils import timezone
from .embedder import embed
from .vector_index import add_to_index, find_nearest

THRESHOLD = settings.CACHE_SIMILARITY_THRESHOLD
TTL = settings.CACHE_TTL_SECONDS


def get_cached_response(prompt: str) -> dict | None:
    from cache_app.models import CacheEntry

    prompt_vector = embed(prompt)
    result = find_nearest(prompt_vector, THRESHOLD)

    if not result:
        return None

    try:
        entry = CacheEntry.objects.get(id=result["doc_id"])
    except CacheEntry.DoesNotExist:
        return None

    entry.hit_count += 1
    entry.last_hit_at = timezone.now()
    entry.save(update_fields=["hit_count", "last_hit_at"])

    return {
        "response": entry.response,
        "similarity": round(result["similarity"], 4),
        "cache_hit": True,
    }


def store_response(prompt: str, response: str) -> None:
    from cache_app.models import CacheEntry

    vector = embed(prompt)
    entry = CacheEntry.objects.create(
        prompt=prompt,
        response=response,
        vector=vector,
    )

    # Add to Redis vector index using the Postgres PK as doc ID
    add_to_index(str(entry.id), prompt, vector)


'''
import json
import redis
from django.conf import settings
from .embedder import embed, cosine_similarity

_redis = redis.from_url(settings.REDIS_URL)
THRESHOLD = settings.CACHE_SIMILARITY_THRESHOLD
TTL = settings.CACHE_TTL_SECONDS
CACHE_KEY_PREFIX = "sem_cache:"



def get_cached_response(prompt: str) -> dict | None:
    # Import here to avoid circular imports at module load time
    from cache_app.models import CacheEntry

    prompt_vector = embed(prompt)
    best_entry = None
    best_score = 0.0

    for entry in CacheEntry.objects.all():
        score = cosine_similarity(prompt_vector, entry.vector)
        if score > best_score:
            best_score = score
            best_entry = entry

    if best_score >= THRESHOLD and best_entry:
        # Track usage
        best_entry.hit_count += 1
        best_entry.last_hit_at = timezone.now()
        best_entry.save(update_fields=["hit_count", "last_hit_at"])

        return {
            "response": best_entry.response,
            "similarity": round(best_score, 4),
            "cache_hit": True,
        }

    return None


def store_response(prompt: str, response: str) -> None:
    from cache_app.models import CacheEntry

    vector = embed(prompt)

    # Save to database
    CacheEntry.objects.create(
        prompt=prompt,
        response=response,
        vector=vector,
    )

    # Also keep Redis as a fast lookup layer
    entry = {"prompt": prompt, "vector": vector, "response": response}
    key = CACHE_KEY_PREFIX + hashlib.md5(prompt.encode()).hexdigest()
    _redis.setex(key, TTL, json.dumps(entry))

'''

'''
import json
import hashlib
import redis
from django.conf import settings
from django.utils import timezone
from .embedder import embed, cosine_similarity

_redis = redis.from_url(settings.REDIS_URL)
THRESHOLD = settings.CACHE_SIMILARITY_THRESHOLD
TTL = settings.CACHE_TTL_SECONDS
CACHE_KEY_PREFIX = "sem_cache:"


def get_cached_response(prompt: str) -> dict | None:
    """
    Check Redis for a semantically similar cached prompt.
    Returns {"response": "...", "similarity": 0.91} or None.
    """
    prompt_vector = embed(prompt)

    # Scan all cached entries and find the closest match
    best_match = None
    best_score = 0.0

    for key in _redis.scan_iter(f"{CACHE_KEY_PREFIX}*"):
        entry = json.loads(_redis.get(key))
        score = cosine_similarity(prompt_vector, entry["vector"])

        if score > best_score:
            best_score = score
            best_match = entry

    if best_score >= THRESHOLD:
        return {
            "response": best_match["response"],
            "similarity": round(best_score, 4),
            "cache_hit": True,
        }

    return None


def store_response(prompt: str, response: str) -> None:
    """
    Save a prompt + its LLM response to Redis with a TTL.
    """
    vector = embed(prompt)
    entry = {
        "prompt": prompt,
        "vector": vector,
        "response": response,
    }
    # Use a hash of the prompt as the Redis key
    import hashlib
    key = CACHE_KEY_PREFIX + hashlib.md5(prompt.encode()).hexdigest()
    _redis.setex(key, TTL, json.dumps(entry))

'''

"""
Detailed Breakdown
Code A — Best Version (Recommended)
Python# Uses vector index
from .vector_index import add_to_index, find_nearest

Uses a proper vector similarity index (likely Redis Vector Search, FAISS, pgvector, etc.).
find_nearest() does efficient nearest neighbor search instead of scanning everything.
Still saves full data in Django model for persistence and analytics.
Updates usage statistics on cache hit.
This is the most production-ready of the three.

Strengths: Fast + Persistent + Analytics
Weakness: Requires a vector index setup (extra code/infra)

Code B — DB Brute Force + Redis Mirror

Loops through every record in the database: CacheEntry.objects.all()
Computes cosine similarity manually on every request.
Also saves a copy to Redis (but doesn't use Redis for lookup — only the DB).
Updates hit statistics.

This is inefficient because it does a full table scan + Python-level comparison on every call.

Code C — Pure Redis Brute Force

Stores everything only in Redis with TTL.
Uses scan_iter() to loop through all keys and compute similarity.
No hit tracking, no persistence beyond Redis TTL.
No Django model involved.

Simplest, but loses all data if Redis is restarted or flushed.

Key Takeaways & Recommendations

Performance Ranking:
Code A >> Code B ≈ Code C

When to use which?
Use Code A → Best choice for real applications (especially if you expect many cached entries).
Use Code B → Only during early development or if you need simple analytics + persistence but have very few entries.
Use Code C → Only for quick prototyping or when you don't care about losing cache.

Common Issues in B and C:
Both do linear search (O(n) time). This becomes very slow as the cache grows.
Code A solves this by using an index.



Final Recommendation:
Code A is clearly the superior approach among the three. It combines persistence, usage tracking, and good performance via the vector index.
Would you like me to also explain how to improve Code A further (e.g. using pgvector, Redis Search, or better indexing strategies)?

"""