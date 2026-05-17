# Semantic Cache

A production-grade semantic caching layer for LLM applications. Instead of calling the LLM on every request, it detects semantically similar prompts and serves precomputed responses — reducing latency from ~2000ms to ~10ms and cutting API costs on repeated questions.



## How It Works

1. Every incoming prompt is converted into a vector using an embedding model
2. The vector is compared against cached entries using cosine similarity
3. If similarity ≥ 0.85, the cached response is returned instantly (cache hit)
4. If below the threshold, the LLM is called, and the result is stored for future use



## Tech Stack

- **Django** — API layer and dashboard
- **PostgreSQL** — persistent storage for cache entries and request logs
- **Redis Stack** — sub-millisecond vector similarity search via HNSW index
- **fastembed** — local embeddings via ONNX runtime (no PyTorch required)
- **OpenAI API** — LLM backend



## Project Structure

```
semantic_cache/
├── manage.py
├── requirements.txt
├── semantic_cache/
│   ├── settings.py
│   └── urls.py
└── cache_app/
    ├── models.py          # CacheEntry and RequestLog
    ├── views.py           # PromptView and DashboardView
    ├── admin.py
    ├── apps.py            # Creates Redis index on startup
    └── services/
        ├── embedder.py    # Converts text to vectors
        ├── cache.py       # Hit/miss logic
        ├── vector_index.py # Redis HNSW index management
        └── llm.py         # OpenAI API call
```

---

## Setup

### Prerequisites

- Python 3.12+
- PostgreSQL
- Redis Stack (for vector search)

### 1. Clone and create a virtual environment

```bash
git clone 'https://github.com/Dannyurfavdev/semantic_cache.git'
cd semantic_cache
python -m venv myenv
source myenv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_key_here
REDIS_URL=redis://localhost:6379
DATABASE_URL=your_postgres_url_here
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Start Redis Stack

```bash
redis-stack-server --daemonize yes
```

### 6. Start the server

```bash
python manage.py runserver
```

---

## Usage

**Send a prompt:**

```bash
curl -X POST http://localhost:8000/api/prompt/ \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the capital of France?"}'
```

**Response (cache miss):**

```json
{
  "response": "The capital of France is Paris.",
  "cache_hit": false,
  "similarity": null,
  "latency_ms": 1843
}
```

**Send a semantically similar prompt:**

```bash
curl -X POST http://localhost:8000/api/prompt/ \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Which city is the capital of France?"}'
```

**Response (cache hit):**

```json
{
  "response": "The capital of France is Paris.",
  "cache_hit": true,
  "similarity": 0.9593,
  "latency_ms": 11
}
```

---

## Dashboard

Visit `http://localhost:8000/api/dashboard/` to view:

- Hit rate over the last 24 hours
- Total cached entries
- Average latency saved per cache hit
- Total LLM calls avoided
- Hits vs misses chart (last 7 days)
- Live request log

---

## Configuration

All tunable settings live in `settings.py`:

| Setting | Default | Description |
|---|---|---|
| `CACHE_SIMILARITY_THRESHOLD` | `0.85` | Minimum similarity score to count as a hit |
| `CACHE_TTL_SECONDS` | `86400` | Cache entry expiry (24 hours) |
| `OPENAI_API_KEY` | — | Your OpenAI API key |
| `REDIS_URL` | `redis://localhost:6379` | Redis connection URL |



## Note on Intel Macs

`sentence-transformers` requires PyTorch 2.4+, which is not available for Intel Mac (x86_64). This project uses **fastembed** instead — same embedding quality, no PyTorch dependency, runs entirely on ONNX runtime.

## License

MIT