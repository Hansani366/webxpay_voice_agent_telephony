"""
RAG Configuration Management
"""

# Import required libraries
import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv(".env")


# RAG Configuration class
@dataclass
class RAGConfig:
    """Configuration class for RAG system"""

    namespace: str = "test_name"

    # Embedding Model Configuration
    # Must be the same model the Pinecone index was built with
    embedding_model_name: str = None

    # Pinecone Configuration
    pinecone_api_key: str = None
    pinecone_index: str = None
    google_api_key: str = None

    # Retrieval Configuration
    top_k: int = None

    def __post_init__(self):
        """Initialize configuration from environment variables"""
        self.embedding_model_name = os.environ.get(
            "EMBEDDING_MODEL", "gemini-embedding-001"
        )
        self.top_k = int(os.environ.get("RAG_TOP_K", "4"))
        self.pinecone_api_key = os.environ.get("PINECONE_API_KEY")
        self.pinecone_index = os.environ.get("PINECONE_INDEX")
        self.google_api_key = os.environ.get("GOOGLE_API_KEY")

        if not self.pinecone_api_key:
            raise ValueError(
                "PINECONE_API_KEY is not set. Add it to your .env or environment."
            )

        if not self.pinecone_index:
            raise ValueError(
                "PINECONE_INDEX is not set. Add it to your .env or environment."
            )

        if not self.google_api_key:
            raise ValueError(
                "GOOGLE_API_KEY is not set. Add it to your .env or environment."
            )

    @classmethod
    def from_env(cls) -> "RAGConfig":
        """Create configuration from environment variables"""
        return cls()


# Global configuration instance
config = RAGConfig.from_env()
