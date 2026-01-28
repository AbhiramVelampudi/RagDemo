# SharePoint RAG API - Production-Grade Intelligent Document Search

**The most advanced RAG system for messy SharePoint/OneNote exports.**

## 🎯 Key Features

### Intelligence Layer
- **Smart Chunking** - Context-aware splitting (respects headings, lists, code blocks)
- **Deduplication** - Content-based similarity detection
- **Metadata Extraction** - Auto-extracts dates, authors, topics, entities
- **Query Enhancement** - Expands queries with synonyms, corrects typos
- **Re-ranking** - Uses cross-encoder for precise relevance scoring
- **Hybrid Search** - Combines semantic (embeddings) + keyword (BM25) search

### Data Cleaning Pipeline
- **Markdown Cleanup** - Fixes broken OneNote export formatting
- **Encoding Fix** - Handles mixed UTF-8/UTF-16/CP1252
- **Link Resolution** - Converts broken SharePoint links
- **Image Handling** - Extracts image descriptions, OCR support
- **Structure Detection** - Identifies headers, lists, tables, code blocks

### Performance
- **Vector Store** - ChromaDB (local) or Pinecone (production)
- **Caching** - Redis for frequent queries
- **Async Processing** - FastAPI + async document ingestion
- **Batch Embeddings** - Optimized OpenAI API calls
- **Smart Pagination** - Efficient large result sets

## 🚀 Tech Stack

- **FastAPI** - Async API framework
- **LangChain** - RAG orchestration
- **ChromaDB** - Vector database
- **OpenAI** - GPT-4 + text-embedding-3-large
- **Sentence Transformers** - Local re-ranking
- **Unstructured** - Document parsing
- **Redis** - Query caching
- **Pydantic** - Data validation

## 📁 Project Structure

```
sharepoint-rag/
├── app/
│   ├── main.py              # FastAPI app
│   ├── api/
│   │   ├── routes/
│   │   │   ├── ingest.py    # Document ingestion endpoints
│   │   │   ├── query.py     # Search/RAG endpoints
│   │   │   └── admin.py     # Admin/stats endpoints
│   ├── core/
│   │   ├── config.py        # Settings & env vars
│   │   ├── vectorstore.py   # ChromaDB client
│   │   └── cache.py         # Redis cache
│   ├── services/
│   │   ├── cleaner.py       # Data cleaning pipeline
│   │   ├── chunker.py       # Smart text chunking
│   │   ├── embedder.py      # Embedding generation
│   │   ├── retriever.py     # Hybrid retrieval
│   │   └── reranker.py      # Cross-encoder re-ranking
│   ├── models/
│   │   ├── documents.py     # Document schemas
│   │   └── queries.py       # Query/response schemas
│   └── utils/
│       ├── markdown.py      # Markdown processing
│       ├── dedup.py         # Deduplication
│       └── metadata.py      # Metadata extraction
├── data/
│   ├── raw/                 # OneNote exports
│   ├── processed/           # Cleaned documents
│   └── chromadb/            # Vector store
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

## 🔧 Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your OpenAI API key

# Run the API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📊 API Endpoints

### Ingestion
- `POST /ingest/folder` - Ingest entire folder of OneNote exports
- `POST /ingest/file` - Ingest single document
- `GET /ingest/status/{job_id}` - Check ingestion status

### Query
- `POST /query` - Semantic search with GPT-4 answer
- `POST /search` - Vector search only (no LLM)
- `POST /hybrid-search` - Combined semantic + keyword search

### Admin
- `GET /stats` - Database statistics
- `POST /reindex` - Rebuild vector index
- `DELETE /collection/{name}` - Delete collection

## 💡 Usage Example

```python
import requests

# Ingest documents
response = requests.post(
    "http://localhost:8000/ingest/folder",
    json={"path": "/path/to/onenote/exports"}
)

# Query with RAG
response = requests.post(
    "http://localhost:8000/query",
    json={
        "query": "What are the project deadlines?",
        "top_k": 5,
        "use_rerank": true,
        "include_sources": true
    }
)

print(response.json()["answer"])
print(response.json()["sources"])
```

## 🎨 Advanced Features

### Smart Query Enhancement
- Typo correction
- Synonym expansion
- Query intent detection
- Multi-language support

### Context-Aware Chunking
- Respects document structure
- Keeps related content together
- Overlapping windows for continuity
- Max 512 tokens per chunk

### Intelligent Re-ranking
- Cross-encoder scores semantic similarity
- Boosts recent documents
- Domain-specific relevance signals

---

Built for messy data. Optimized for accuracy. Production-ready. 🚀
