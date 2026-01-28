"""
Comprehensive Accuracy Test for SharePoint RAG API

Tests the system with realistic queries and evaluates accuracy.
"""

import requests
import json
import time
from typing import List, Dict

API_BASE = "http://localhost:8000"

# Ground truth answers for accuracy evaluation
GROUND_TRUTH = {
    "When is the final deadline for Project Alpha?": {
        "expected_answer": "May 15, 2026",
        "should_contain": ["May 15", "2026"],
        "category": "factual_date"
    },
    "What is the total budget for Project Alpha?": {
        "expected_answer": "$250,000",
        "should_contain": ["250,000", "$250"],
        "category": "factual_number"
    },
    "Who is the Project Manager?": {
        "expected_answer": "Sarah Johnson",
        "should_contain": ["Sarah", "Johnson"],
        "category": "factual_person"
    },
    "What programming language is used for the backend?": {
        "expected_answer": "Python 3.11",
        "should_contain": ["Python"],
        "category": "technical_detail"
    },
    "Which database is being used?": {
        "expected_answer": "PostgreSQL 15",
        "should_contain": ["PostgreSQL"],
        "category": "technical_detail"
    },
    "What are the main phases of the project timeline?": {
        "expected_answer": "Phase 1: Planning (Feb), Phase 2: Development (Mar-Apr), Phase 3: Deployment (May)",
        "should_contain": ["Planning", "Development", "Deployment"],
        "category": "conceptual_list"
    },
    "What is the target API response time?": {
        "expected_answer": "Less than 200ms",
        "should_contain": ["200", "ms"],
        "category": "technical_metric"
    },
    "What are the high priority risks mentioned?": {
        "expected_answer": "Data migration issues, Third-party API downtime, Timeline delays",
        "should_contain": ["Data migration", "API downtime", "Timeline"],
        "category": "conceptual_list"
    },
    "When is the database migration scheduled?": {
        "expected_answer": "March 1-15, 2026",
        "should_contain": ["March", "1-15"],
        "category": "factual_date"
    },
    "What third-party APIs are being integrated?": {
        "expected_answer": "Salesforce REST API, HubSpot API v3, SendGrid, Stripe",
        "should_contain": ["Salesforce", "HubSpot"],
        "category": "technical_detail"
    },
    "How many customer records need to be migrated?": {
        "expected_answer": "50,000+",
        "should_contain": ["50,000", "50000"],
        "category": "factual_number"
    },
    "What was Emily's concern about the Salesforce integration?": {
        "expected_answer": "API rate limits of 100,000 calls/day might not be enough during data migration",
        "should_contain": ["rate limit", "100,000", "migration"],
        "category": "contextual_reasoning"
    },
    "What authentication method will be used?": {
        "expected_answer": "JWT tokens with MFA (multi-factor authentication)",
        "should_contain": ["JWT", "MFA", "multi-factor"],
        "category": "technical_detail"
    },
    "What is the Recovery Time Objective?": {
        "expected_answer": "1 hour",
        "should_contain": ["1 hour", "RTO"],
        "category": "technical_metric"
    },
    "How many lines of code does the legacy CRM have?": {
        "expected_answer": "Approximately 180,000 lines",
        "should_contain": ["180,000", "180000"],
        "category": "factual_number"
    }
}


def ingest_sample_data():
    """Ingest the sample SharePoint documents"""
    print("\n" + "="*70)
    print("📥 INGESTING SAMPLE DATA")
    print("="*70)
    
    response = requests.post(
        f"{API_BASE}/ingest/folder",
        json={
            "folder_path": "./data/raw",
            "recursive": True
        }
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Successfully ingested {result['processed_files']} files")
        print(f"✅ Created {result['total_chunks']} chunks")
        return True
    else:
        print(f"\n❌ Ingestion failed: {response.text}")
        return False


def evaluate_answer(query: str, answer: str, ground_truth: Dict) -> Dict:
    """Evaluate answer accuracy against ground truth"""
    
    # Check if expected terms are in the answer
    contains_all = all(
        term.lower() in answer.lower() 
        for term in ground_truth['should_contain']
    )
    
    # Calculate simple accuracy score
    found_terms = sum(
        1 for term in ground_truth['should_contain']
        if term.lower() in answer.lower()
    )
    accuracy = (found_terms / len(ground_truth['should_contain'])) * 100
    
    return {
        "query": query,
        "answer": answer[:200] + "..." if len(answer) > 200 else answer,
        "expected": ground_truth['expected_answer'],
        "category": ground_truth['category'],
        "contains_all_terms": contains_all,
        "accuracy_score": accuracy,
        "found_terms": found_terms,
        "total_terms": len(ground_truth['should_contain'])
    }


def test_query_accuracy(query: str, ground_truth: Dict) -> Dict:
    """Test a single query and evaluate accuracy"""
    
    print(f"\n{'─'*70}")
    print(f"❓ Query: {query}")
    print(f"📚 Category: {ground_truth['category']}")
    
    response = requests.post(
        f"{API_BASE}/query",
        json={
            "query": query,
            "top_k": 5,
            "use_rerank": True,
            "include_sources": True
        }
    )
    
    if response.status_code != 200:
        print(f"❌ API Error: {response.text}")
        return None
    
    result = response.json()
    answer = result['answer']
    processing_time = result['processing_time_ms']
    
    # Evaluate accuracy
    evaluation = evaluate_answer(query, answer, ground_truth)
    
    # Print results
    print(f"\n💡 Answer:\n{answer}")
    print(f"\n✓ Expected: {ground_truth['expected_answer']}")
    print(f"⏱️  Processing Time: {processing_time}ms")
    print(f"📊 Accuracy Score: {evaluation['accuracy_score']:.1f}%")
    print(f"✅ Found Terms: {evaluation['found_terms']}/{evaluation['total_terms']}")
    
    if evaluation['contains_all_terms']:
        print("🎯 PASS - All key terms found!")
    else:
        print("⚠️  PARTIAL - Some terms missing")
    
    # Show top source
    if result['sources']:
        top_source = result['sources'][0]
        print(f"\n📄 Top Source: {top_source['metadata'].get('source', 'unknown')}")
        if 'rerank_score' in top_source['metadata']:
            print(f"🔍 Relevance Score: {top_source['metadata']['rerank_score']:.4f}")
    
    return evaluation


def run_accuracy_tests():
    """Run all accuracy tests and generate report"""
    
    print("\n" + "="*70)
    print("🎯 ACCURACY EVALUATION")
    print("="*70)
    
    results = []
    
    for query, ground_truth in GROUND_TRUTH.items():
        time.sleep(0.5)  # Rate limiting
        evaluation = test_query_accuracy(query, ground_truth)
        if evaluation:
            results.append(evaluation)
    
    # Generate summary report
    print("\n" + "="*70)
    print("📊 ACCURACY REPORT")
    print("="*70)
    
    total_queries = len(results)
    perfect_matches = sum(1 for r in results if r['contains_all_terms'])
    avg_accuracy = sum(r['accuracy_score'] for r in results) / total_queries
    
    print(f"\nTotal Queries Tested: {total_queries}")
    print(f"Perfect Matches: {perfect_matches} ({perfect_matches/total_queries*100:.1f}%)")
    print(f"Average Accuracy Score: {avg_accuracy:.1f}%")
    
    # Breakdown by category
    categories = {}
    for result in results:
        cat = result['category']
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(result['accuracy_score'])
    
    print("\n📈 Accuracy by Category:")
    for cat, scores in categories.items():
        avg_score = sum(scores) / len(scores)
        print(f"  • {cat}: {avg_score:.1f}% ({len(scores)} queries)")
    
    # Detailed results table
    print("\n📋 Detailed Results:")
    print(f"{'Query':<50} {'Accuracy':<10} {'Status':<10}")
    print("─" * 70)
    
    for result in results:
        query_short = result['query'][:47] + "..." if len(result['query']) > 50 else result['query']
        status = "✅ PASS" if result['contains_all_terms'] else "⚠️ PARTIAL"
        print(f"{query_short:<50} {result['accuracy_score']:.1f}%      {status}")
    
    # Final grade
    print("\n" + "="*70)
    if avg_accuracy >= 90:
        grade = "A+ 🏆"
        verdict = "EXCELLENT - Production Ready!"
    elif avg_accuracy >= 80:
        grade = "A 🎯"
        verdict = "VERY GOOD - Minor improvements possible"
    elif avg_accuracy >= 70:
        grade = "B+ 👍"
        verdict = "GOOD - Some tuning recommended"
    elif avg_accuracy >= 60:
        grade = "B 📈"
        verdict = "ACCEPTABLE - Needs optimization"
    else:
        grade = "C ⚠️"
        verdict = "NEEDS WORK - Review chunking and retrieval"
    
    print(f"FINAL GRADE: {grade}")
    print(f"VERDICT: {verdict}")
    print("="*70)
    
    return results


def main():
    """Run full accuracy test suite"""
    
    print("\n" + "="*70)
    print("🚀 SHAREPOINT RAG - ACCURACY TEST SUITE")
    print("="*70)
    
    # Check API health
    try:
        health = requests.get(f"{API_BASE}/health", timeout=5)
        if health.status_code != 200:
            print("❌ API is not healthy!")
            return
        print("✅ API is healthy")
    except:
        print("❌ Cannot connect to API. Make sure it's running on http://localhost:8000")
        return
    
    # Ingest sample data
    if not ingest_sample_data():
        return
    
    print("\n⏳ Waiting 2 seconds for indexing...")
    time.sleep(2)
    
    # Run accuracy tests
    results = run_accuracy_tests()
    
    print("\n✅ Testing complete!")
    print("\n💡 Note: This tests retrieval accuracy. GPT-4 may rephrase answers")
    print("   but should include all key information from the context.")


if __name__ == "__main__":
    main()
