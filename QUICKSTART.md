# 🚀 Quick Start Guide

## Prerequisites

- Python 3.10+
- OpenAI API Key
- OneNote/SharePoint markdown exports

## Installation

### 1. Clone/Navigate to Project

```bash
cd sharepoint-rag
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Set Environment Variables

```bash
# Copy example
cp .env.example .env

# Edit .env and add your OpenAI API key
# Windows: notepad .env
# Mac/Linux: nano .env
```

**Required:** Set your `OPENAI_API_KEY` in `.env`

## Usage

### Start the API

```bash
uvicorn app.main:app --reload
```

API will be available at: **http://localhost:8000**

Interactive docs: **http://localhost:8000/docs**

### Ingest Your Data

**Option 1: Single File**

```bash
curl -X POST "http://localhost:8000/ingest/file" \
  -H "Content-Type: application/json" \
  -d '{"file_path": "./data/raw/my-document.md"}'
```

**Option 2: Entire Folder**

```bash
curl -X POST "http://localhost:8000/ingest/folder" \
  -H "Content-Type: application/json" \
  -d '{"folder_path": "./data/raw", "recursive": true}'
```

### Query Your Data

**Simple Search (Vector only)**

```bash
curl -X POST "http://localhost:8000/search" \
  -H "Content-Type: application/json" \
  -d '{"query": "project deadlines", "top_k": 5}'
```

**RAG Query (GPT-4 Answer)**

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the key project milestones?",
    "top_k": 5,
    "use_rerank": true,
    "include_sources": true
  }'
```

## Python Usage

```python
import requests

# Ingest documents
requests.post(
    "http://localhost:8000/ingest/folder",
    json={"folder_path": "/path/to/onenote/exports"}
)

# Query
response = requests.post(
    "http://localhost:8000/query",
    json={
        "query": "What are the project requirements?",
        "top_k": 5,
        "use_rerank": True
    }
)

print(response.json()["answer"])
```

## Test the System

Run the comprehensive test suite:

```bash
python test_api.py
```

This will:
1. Check API health
2. Create test documents
3. Ingest them
4. Run search queries
5. Test RAG queries
6. Show stats

## View Stats

```bash
curl http://localhost:8000/stats
```

## Interactive API Docs

Visit **http://localhost:8000/docs** for Swagger UI with:
- All endpoints documented
- Try-it-out functionality
- Request/response schemas

## Troubleshooting

### "Collection not found"

Ingest documents first using `/ingest/file` or `/ingest/folder`

### "OpenAI API Error"

Check your API key in `.env`:
- Must start with `sk-`
- Must have credits
- Set as `OPENAI_API_KEY=sk-...`

### Slow queries

- Reduce `top_k` (fewer results = faster)
- Set `use_rerank=false` (skip cross-encoder)
- Use `/search` instead of `/query` (skip GPT-4)

### Import errors

```bash
pip install --upgrade -r requirements.txt
```

## Next Steps

1. Place your OneNote exports in `./data/raw/`
2. Ingest them via `/ingest/folder`
3. Start querying!

## Production Deployment

For production:
1. Use Pinecone instead of ChromaDB (cloud vector DB)
2. Add Redis for caching
3. Use Gunicorn with multiple workers
4. Add authentication (API keys)
5. Set up logging/monitoring

---

**Need help?** Check the main README.md or API docs at `/docs`
