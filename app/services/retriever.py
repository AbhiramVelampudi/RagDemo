from typing import List
from langchain.schema import Document
from langchain_chroma import Chroma
from rank_bm25 import BM25Okapi
import logging

logger = logging.getLogger(__name__)


class HybridRetriever:
    """
    Hybrid retrieval combining:
    1. Semantic search (vector embeddings)
    2. Keyword search (BM25)
    
    Provides better results for both conceptual and specific queries.
    """
    
    def __init__(self, semantic_weight: float = 0.7):
        """
        Args:
            semantic_weight: Weight for semantic scores (0-1)
                            keyword weight = 1 - semantic_weight
        """
        self.semantic_weight = semantic_weight
        self.keyword_weight = 1 - semantic_weight
    
    def retrieve(
        self,
        query: str,
        vectorstore: Chroma,
        top_k: int = 5
    ) -> List[Document]:
        """
        Hybrid retrieval combining semantic and keyword search
        
        Args:
            query: Search query
            vectorstore: ChromaDB vectorstore
            top_k: Number of results to return
            
        Returns:
            List of ranked documents
        """
        try:
            # 1. Semantic search (vector similarity)
            semantic_results = vectorstore.similarity_search_with_score(
                query=query,
                k=top_k * 2  # Get more candidates for fusion
            )
            
            # 2. Keyword search (BM25)
            # Get all documents for BM25 ranking
            all_docs = vectorstore.similarity_search(query="", k=1000)
            
            if not all_docs:
                logger.warning("No documents found in vectorstore")
                return []
            
            # Prepare corpus for BM25
            corpus = [doc.page_content for doc in all_docs]
            tokenized_corpus = [doc.lower().split() for doc in corpus]
            
            # Build BM25 index
            bm25 = BM25Okapi(tokenized_corpus)
            
            # Get BM25 scores
            tokenized_query = query.lower().split()
            bm25_scores = bm25.get_scores(tokenized_query)
            
            # 3. Reciprocal Rank Fusion (RRF)
            # Combine semantic and keyword scores
            fused_scores = {}
            
            # Add semantic scores
            for i, (doc, score) in enumerate(semantic_results):
                doc_id = id(doc)
                # Convert similarity distance to score (lower is better)
                semantic_score = 1 / (1 + score)  
                fused_scores[doc_id] = {
                    'doc': doc,
                    'semantic_score': semantic_score,
                    'semantic_rank': i + 1,
                    'keyword_score': 0,
                    'keyword_rank': 9999
                }
            
            # Add keyword scores
            for i, (doc, bm25_score) in enumerate(
                sorted(zip(all_docs, bm25_scores), key=lambda x: x[1], reverse=True)[:top_k * 2]
            ):
                doc_id = id(doc)
                if doc_id in fused_scores:
                    fused_scores[doc_id]['keyword_score'] = bm25_score
                    fused_scores[doc_id]['keyword_rank'] = i + 1
                else:
                    fused_scores[doc_id] = {
                        'doc': doc,
                        'semantic_score': 0,
                        'semantic_rank': 9999,
                        'keyword_score': bm25_score,
                        'keyword_rank': i + 1
                    }
            
            # Calculate RRF scores
            k_constant = 60  # RRF constant
            for doc_id in fused_scores:
                semantic_rrf = 1 / (k_constant + fused_scores[doc_id]['semantic_rank'])
                keyword_rrf = 1 / (k_constant + fused_scores[doc_id]['keyword_rank'])
                
                fused_scores[doc_id]['rrf_score'] = (
                    self.semantic_weight * semantic_rrf +
                    self.keyword_weight * keyword_rrf
                )
            
            # Sort by fused score
            sorted_results = sorted(
                fused_scores.values(),
                key=lambda x: x['rrf_score'],
                reverse=True
            )[:top_k]
            
            # Return documents with scores
            final_docs = []
            for result in sorted_results:
                doc = result['doc']
                doc.metadata['fusion_score'] = result['rrf_score']
                doc.metadata['semantic_score'] = result['semantic_score']
                doc.metadata['keyword_score'] = result['keyword_score']
                final_docs.append(doc)
            
            logger.info(f"Retrieved {len(final_docs)} documents using hybrid search")
            return final_docs
            
        except Exception as e:
            logger.error(f"Error in hybrid retrieval: {e}")
            # Fallback to semantic search only
            semantic_results = vectorstore.similarity_search(query=query, k=top_k)
            return semantic_results
