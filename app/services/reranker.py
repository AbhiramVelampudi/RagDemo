from typing import List
from langchain.schema import Document
from sentence_transformers import CrossEncoder
import logging

logger = logging.getLogger(__name__)


class RerankerService:
    """
    Re-ranks search results using a cross-encoder model.
    
    Cross-encoders are more accurate than bi-encoders (embeddings)
    but slower, so we use them as a second-stage ranker.
    """
    
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        """
        Initialize cross-encoder model
        
        Args:
            model_name: HuggingFace cross-encoder model name
        """
        try:
            self.model = CrossEncoder(model_name)
            logger.info(f"Loaded re-ranker model: {model_name}")
        except Exception as e:
            logger.error(f"Failed to load re-ranker: {e}")
            self.model = None
    
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: int = 5
    ) -> List[Document]:
        """
        Re-rank documents using cross-encoder
        
        Args:
            query: Search query
            documents: List of candidate documents
            top_k: Number of top documents to return
            
        Returns:
            Re-ranked list of documents
        """
        if not self.model or not documents:
            return documents[:top_k]
        
        try:
            # Prepare query-document pairs
            pairs = [
                [query, doc.page_content[:512]]  # Limit context for speed
                for doc in documents
            ]
            
            # Get cross-encoder scores
            scores = self.model.predict(pairs)
            
            # Attach scores to documents
            for doc, score in zip(documents, scores):
                doc.metadata['rerank_score'] = float(score)
            
            # Sort by score (descending)
            reranked = sorted(
                documents,
                key=lambda x: x.metadata.get('rerank_score', 0),
                reverse=True
            )[:top_k]
            
            logger.info(f"Re-ranked {len(documents)} docs -> top {len(reranked)}")
            return reranked
            
        except Exception as e:
            logger.error(f"Error in re-ranking: {e}")
            # Fallback to original order
            return documents[:top_k]
