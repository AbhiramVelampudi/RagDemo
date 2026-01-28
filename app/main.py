from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import os
from pathlib import Path

from app.core.config import get_settings
from app.services.cleaner import DocumentCleaner
from app.services.chunker import SmartChunker
from app.services.embedder import EmbeddingService
from app.services.retriever import HybridRetriever
from app.services.reranker import RerankerService
from app.core.vectorstore import VectorStoreManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="SharePoint RAG API",
    description="Production-grade RAG system for messy SharePoint/OneNote exports",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Settings
settings = get_settings()

# Initialize services
cleaner = DocumentCleaner()
chunker = SmartChunker(
    chunk_size=settings.chunk_size,
    chunk_overlap=settings.chunk_overlap,
    min_chunk_size=settings.min_chunk_size
)
embedder = EmbeddingService()
vectorstore_manager = VectorStoreManager()
retriever = HybridRetriever()
reranker = RerankerService() if settings.use_rerank else None


# ==================== REQUEST/RESPONSE MODELS ====================

class IngestFileRequest(BaseModel):
    file_path: str = Field(..., description="Path to markdown file")
    collection_name: Optional[str] = Field(None, description="Custom collection name")


class IngestFolderRequest(BaseModel):
    folder_path: str = Field(..., description="Path to folder with markdown files")
    recursive: bool = Field(True, description="Process subfolders recursively")
    collection_name: Optional[str] = Field(None, description="Custom collection name")


class QueryRequest(BaseModel):
    query: str = Field(..., description="Search query")
    top_k: int = Field(5, ge=1, le=settings.max_top_k, description="Number of results")
    use_rerank: bool = Field(True, description="Use cross-encoder re-ranking")
    include_sources: bool = Field(True, description="Include source documents")
    collection_name: Optional[str] = Field(None, description="Search specific collection")


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    top_k: int = Field(5, ge=1, le=settings.max_top_k)
    filter_metadata: Optional[Dict[str, Any]] = Field(None, description="Metadata filters")
    collection_name: Optional[str] = Field(None)


class QueryResponse(BaseModel):
    answer: str = Field(..., description="GPT-4 generated answer")
    sources: List[Dict[str, Any]] = Field(..., description="Source documents")
    query: str
    processing_time_ms: float


class SearchResponse(BaseModel):
    results: List[Dict[str, Any]]
    total_results: int
    query: str
    processing_time_ms: float


# ==================== HEALTH CHECK ====================

@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "healthy",
        "service": "SharePoint RAG API",
        "version": "1.0.0",
        "endpoints": {
            "ingest": "/ingest/*",
            "query": "/query",
            "search": "/search",
            "stats": "/stats"
        }
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        # Check vectorstore
        collections = vectorstore_manager.list_collections()
        
        return {
            "status": "healthy",
            "vectorstore": "connected",
            "collections": len(collections),
            "embedding_model": settings.embedding_model,
            "llm_model": settings.llm_model
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== INGESTION ENDPOINTS ====================

@app.post("/ingest/file")
async def ingest_file(request: IngestFileRequest, background_tasks: BackgroundTasks):
    """Ingest a single markdown file"""
    try:
        file_path = Path(request.file_path)
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
        
        if not file_path.suffix.lower() in ['.md', '.markdown', '.txt']:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_path.suffix}"
            )
        
        logger.info(f"Ingesting file: {file_path}")
        
        # Read file
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            raw_text = f.read()
        
        # Clean text
        cleaned_text = cleaner.clean(raw_text, str(file_path))
        
        # Extract metadata
        metadata = cleaner.extract_metadata(cleaned_text, str(file_path))
        
        # Chunk document
        chunks = chunker.chunk_document(cleaned_text, metadata)
        chunks = chunker.merge_small_chunks(chunks)
        
        # Generate embeddings and store
        collection_name = request.collection_name or settings.collection_name
        vectorstore = vectorstore_manager.get_or_create_collection(collection_name)
        
        # Add documents
        texts = [doc.page_content for doc in chunks]
        metadatas = [doc.metadata for doc in chunks]
        
        vectorstore.add_texts(texts=texts, metadatas=metadatas)
        
        stats = chunker.get_chunk_statistics(chunks)
        
        logger.info(f"Successfully ingested {file_path}: {stats['total_chunks']} chunks")
        
        return {
            "status": "success",
            "file": str(file_path),
            "collection": collection_name,
            "chunks_created": stats['total_chunks'],
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"Error ingesting file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest/folder")
async def ingest_folder(request: IngestFolderRequest):
    """Ingest all markdown files in a folder"""
    try:
        folder_path = Path(request.folder_path)
        
        if not folder_path.exists():
            raise HTTPException(status_code=404, detail=f"Folder not found: {folder_path}")
        
        # Find all markdown files
        pattern = "**/*.md" if request.recursive else "*.md"
        md_files = list(folder_path.glob(pattern))
        md_files.extend(folder_path.glob("**/*.markdown" if request.recursive else "*.markdown"))
        
        if not md_files:
            raise HTTPException(
                status_code=404,
                detail=f"No markdown files found in {folder_path}"
            )
        
        logger.info(f"Found {len(md_files)} markdown files in {folder_path}")
        
        collection_name = request.collection_name or settings.collection_name
        vectorstore = vectorstore_manager.get_or_create_collection(collection_name)
        
        total_chunks = 0
        processed_files = 0
        errors = []
        
        for file_path in md_files:
            try:
                # Read and clean
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    raw_text = f.read()
                
                cleaned_text = cleaner.clean(raw_text, str(file_path))
                metadata = cleaner.extract_metadata(cleaned_text, str(file_path))
                
                # Chunk
                chunks = chunker.chunk_document(cleaned_text, metadata)
                chunks = chunker.merge_small_chunks(chunks)
                
                # Store
                texts = [doc.page_content for doc in chunks]
                metadatas = [doc.metadata for doc in chunks]
                
                vectorstore.add_texts(texts=texts, metadatas=metadatas)
                
                total_chunks += len(chunks)
                processed_files += 1
                
                logger.info(f"Processed {file_path.name}: {len(chunks)} chunks")
                
            except Exception as e:
                error_msg = f"Error processing {file_path.name}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        return {
            "status": "success",
            "folder": str(folder_path),
            "collection": collection_name,
            "processed_files": processed_files,
            "total_files": len(md_files),
            "total_chunks": total_chunks,
            "errors": errors if errors else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting folder: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== QUERY ENDPOINTS ====================

@app.post("/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    """
    RAG query with GPT-4 answer generation
    
    This is the main endpoint for intelligent question answering.
    """
    import time
    start_time = time.time()
    
    try:
        collection_name = request.collection_name or settings.collection_name
        vectorstore = vectorstore_manager.get_collection(collection_name)
        
        if not vectorstore:
            raise HTTPException(
                status_code=404,
                detail=f"Collection '{collection_name}' not found"
            )
        
        # Retrieve relevant documents
        results = retriever.retrieve(
            query=request.query,
            vectorstore=vectorstore,
            top_k=request.top_k * 2 if request.use_rerank else request.top_k
        )
        
        # Re-rank if enabled
        if request.use_rerank and reranker:
            results = reranker.rerank(request.query, results, top_k=request.top_k)
        else:
            results = results[:request.top_k]
        
        # Generate answer with GPT-4
        from langchain_openai import ChatOpenAI
        from langchain.chains import LLMChain
        from langchain.prompts import PromptTemplate
        
        # Build context from results
        context = "\n\n".join([
            f"[Source {i+1}]\n{doc.page_content}"
            for i, doc in enumerate(results)
        ])
        
        # Create prompt
        prompt = PromptTemplate(
            input_variables=["context", "question"],
            template="""You are an intelligent assistant with access to SharePoint documentation.

Use the following context to answer the question. If you cannot find the answer in the context, say so clearly.

Context:
{context}

Question: {question}

Answer (be specific and cite sources when possible):"""
        )
        
        llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.max_tokens
        )
        
        chain = LLMChain(llm=llm, prompt=prompt)
        
        answer = chain.run(context=context, question=request.query)
        
        # Prepare sources
        sources = []
        if request.include_sources:
            sources = [
                {
                    "content": doc.page_content[:500] + "...",
                    "metadata": doc.metadata,
                    "score": getattr(doc, 'score', None)
                }
                for doc in results
            ]
        
        processing_time = (time.time() - start_time) * 1000
        
        return QueryResponse(
            answer=answer.strip(),
            sources=sources,
            query=request.query,
            processing_time_ms=round(processing_time, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    Vector search without LLM answer generation
    
    Faster alternative when you just need source documents.
    """
    import time
    start_time = time.time()
    
    try:
        collection_name = request.collection_name or settings.collection_name
        vectorstore = vectorstore_manager.get_collection(collection_name)
        
        if not vectorstore:
            raise HTTPException(
                status_code=404,
                detail=f"Collection '{collection_name}' not found"
            )
        
        # Search with optional filters
        if request.filter_metadata:
            results = vectorstore.similarity_search(
                query=request.query,
                k=request.top_k,
                filter=request.filter_metadata
            )
        else:
            results = vectorstore.similarity_search(
                query=request.query,
                k=request.top_k
            )
        
        # Format results
        formatted_results = [
            {
                "content": doc.page_content,
                "metadata": doc.metadata
            }
            for doc in results
        ]
        
        processing_time = (time.time() - start_time) * 1000
        
        return SearchResponse(
            results=formatted_results,
            total_results=len(formatted_results),
            query=request.query,
            processing_time_ms=round(processing_time, 2)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== ADMIN ENDPOINTS ====================

@app.get("/stats")
async def get_stats():
    """Get database statistics"""
    try:
        collections = vectorstore_manager.list_collections()
        
        stats = {
            "total_collections": len(collections),
            "collections": []
        }
        
        for collection_name in collections:
            vectorstore = vectorstore_manager.get_collection(collection_name)
            if vectorstore:
                count = vectorstore._collection.count()
                stats["collections"].append({
                    "name": collection_name,
                    "document_count": count
                })
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/collection/{collection_name}")
async def delete_collection(collection_name: str):
    """Delete a collection"""
    try:
        vectorstore_manager.delete_collection(collection_name)
        logger.info(f"Deleted collection: {collection_name}")
        
        return {
            "status": "success",
            "message": f"Collection '{collection_name}' deleted"
        }
        
    except Exception as e:
        logger.error(f"Error deleting collection: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
