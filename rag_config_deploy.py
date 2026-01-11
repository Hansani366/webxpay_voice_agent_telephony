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

    # Model Configuration
    model_name: str = "gemini-2.5-flash"
    model_provider: str = "google_genai"

    # Embedding Model Configuration
    embedding_model_name: str = "gemini-embedding-001"

    # Pinecone Configuration
    pinecone_api_key: str = None
    pinecone_index: str = None
    google_api_key: str = None

    # Text Splitting Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval Configuration
    top_k: int = 4

    def __post_init__(self):
        """Initialize configuration from environment variables"""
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
