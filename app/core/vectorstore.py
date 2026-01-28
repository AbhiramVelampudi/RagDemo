from typing import Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)

class VectorStoreManager:
    """Manages ChromaDB vectorstore instances"""
    
    def __init__(self):
        self.settings = get_settings()
        
        # Initialize ChromaDB client
        self.client = chromadb.Client(ChromaSettings(
            persist_directory=self.settings.chroma_persist_dir,
            anonymized_telemetry=False
        ))
        
        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(
            model=self.settings.embedding_model,
            dimensions=self.settings.embedding_dimensions
        )
        
        logger.info(f"ChromaDB initialized at {self.settings.chroma_persist_dir}")
    
    def get_or_create_collection(self, collection_name: str) -> Chroma:
        """Get existing collection or create new one"""
        try:
            vectorstore = Chroma(
                client=self.client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
            logger.info(f"Using collection: {collection_name}")
            return vectorstore
            
        except Exception as e:
            logger.error(f"Error getting/creating collection: {e}")
            raise
    
    def get_collection(self, collection_name: str) -> Optional[Chroma]:
        """Get existing collection (returns None if doesn't exist)"""
        try:
            # Check if collection exists
            collections = [c.name for c in self.client.list_collections()]
            
            if collection_name not in collections:
                return None
            
            return Chroma(
                client=self.client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
        except Exception as e:
            logger.error(f"Error getting collection: {e}")
            return None
    
    def list_collections(self) -> list[str]:
        """List all collections"""
        try:
            collections = self.client.list_collections()
            return [c.name for c in collections]
        except Exception as e:
            logger.error(f"Error listing collections: {e}")
            return []
    
    def delete_collection(self, collection_name: str):
        """Delete a collection"""
        try:
            self.client.delete_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
        except Exception as e:
            logger.error(f"Error deleting collection: {e}")
            raise
