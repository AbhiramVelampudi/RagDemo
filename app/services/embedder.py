from langchain_openai import OpenAIEmbeddings
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Handles text embedding generation with OpenAI"""
    
    def __init__(self):
        self.settings = get_settings()
        self.embeddings = OpenAIEmbeddings(
            model=self.settings.embedding_model,
            dimensions=self.settings.embedding_dimensions
        )
        logger.info(f"Embedding service initialized: {self.settings.embedding_model}")
    
    def embed_query(self, text: str) -> list[float]:
        """Generate embedding for a query"""
        try:
            return self.embeddings.embed_query(text)
        except Exception as e:
            logger.error(f"Error embedding query: {e}")
            raise
    
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple documents"""
        try:
            return self.embeddings.embed_documents(texts)
        except Exception as e:
            logger.error(f"Error embedding documents: {e}")
            raise
