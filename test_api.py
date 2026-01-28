"""
Test script for SharePoint RAG API

Run this after starting the API to verify everything works.
"""

import requests
import json
from pathlib import Path

API_BASE = "http://localhost:8000"


def test_health():
    """Test health check endpoint"""
    print("\n🔍 Testing health check...")
    response = requests.get(f"{API_BASE}/health")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    return response.status_code == 200


def test_ingest_file(file_path: str):
    """Test ingesting a single file"""
    print(f"\n📄 Testing file ingestion: {file_path}")
    
    response = requests.post(
        f"{API_BASE}/ingest/file",
        json={"file_path": file_path}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
        return True
    else:
        print(f"Error: {response.text}")
        return False


def test_ingest_folder(folder_path: str):
    """Test ingesting a folder"""
    print(f"\n📁 Testing folder ingestion: {folder_path}")
    
    response = requests.post(
        f"{API_BASE}/ingest/folder",
        json={
            "folder_path": folder_path,
            "recursive": True
        }
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Processed: {result['processed_files']}/{result['total_files']} files")
        print(f"✅ Total chunks: {result['total_chunks']}")
        if result.get('errors'):
            print(f"⚠️ Errors: {result['errors']}")
        return True
    else:
        print(f"Error: {response.text}")
        return False


def test_search(query: str):
    """Test vector search"""
    print(f"\n🔎 Testing search: '{query}'")
    
    response = requests.post(
        f"{API_BASE}/search",
        json={"query": query, "top_k": 3}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Found {result['total_results']} results")
        print(f"⏱️ Time: {result['processing_time_ms']}ms")
        
        for i, doc in enumerate(result['results'][:2]):
            print(f"\n--- Result {i+1} ---")
            print(f"Content: {doc['content'][:200]}...")
            print(f"Source: {doc['metadata'].get('source', 'unknown')}")
        
        return True
    else:
        print(f"Error: {response.text}")
        return False


def test_query_rag(query: str):
    """Test RAG query with GPT-4"""
    print(f"\n💬 Testing RAG query: '{query}'")
    
    response = requests.post(
        f"{API_BASE}/query",
        json={
            "query": query,
            "top_k": 5,
            "use_rerank": True,
            "include_sources": True
        }
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Answer:\n{result['answer']}\n")
        print(f"⏱️ Time: {result['processing_time_ms']}ms")
        print(f"📚 Sources: {len(result['sources'])}")
        
        for i, source in enumerate(result['sources'][:2]):
            print(f"\n--- Source {i+1} ---")
            print(f"{source['content'][:150]}...")
            if 'rerank_score' in source['metadata']:
                print(f"Rerank score: {source['metadata']['rerank_score']:.4f}")
        
        return True
    else:
        print(f"Error: {response.text}")
        return False


def test_stats():
    """Test stats endpoint"""
    print("\n📊 Testing stats...")
    
    response = requests.get(f"{API_BASE}/stats")
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
    return response.status_code == 200


def main():
    """Run all tests"""
    print("=" * 60)
    print("🚀 SharePoint RAG API Test Suite")
    print("=" * 60)
    
    # 1. Health check
    if not test_health():
        print("\n❌ API is not healthy. Make sure it's running!")
        return
    
    # 2. Stats before ingestion
    test_stats()
    
    # 3. Ingest test data
    # Create a test markdown file
    test_file = Path("./data/raw/test.md")
    test_file.parent.mkdir(parents=True, exist_ok=True)
    
    test_content = """# Project Overview

This is a test document for the SharePoint RAG system.

## Key Features

- Intelligent document chunking
- Hybrid search (semantic + keyword)
- Cross-encoder re-ranking
- GPT-4 answer generation

## Project Timeline

The project deadline is March 15, 2026.

### Milestones

1. Data ingestion pipeline - February 1
2. Search optimization - February 15
3. API deployment - March 1
4. Final testing - March 10

## Technical Stack

We are using FastAPI, LangChain, ChromaDB, and OpenAI GPT-4.
"""
    
    test_file.write_text(test_content)
    print(f"\n📝 Created test file: {test_file}")
    
    # Ingest the test file
    if not test_ingest_file(str(test_file)):
        print("\n❌ Ingestion failed!")
        return
    
    # 4. Test search
    test_search("project deadline")
    test_search("technical stack")
    
    # 5. Test RAG query
    test_query_rag("When is the project deadline and what are the key milestones?")
    test_query_rag("What technologies are we using?")
    
    # 6. Stats after ingestion
    test_stats()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
