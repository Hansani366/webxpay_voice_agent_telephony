"""
Information Retrieval Tool (Retrieval Only - No Generation)
"""

# Required Imports
import logging
from typing import List, Dict, Optional, Any
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document
from pinecone import Pinecone
from rag_config_deploy import RAGConfig

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Document Retrieval Tool Class
class RetrievalTool:
    """
    Document retrieval tool for finding relevant information from vector store
    (No answer generation - returns raw retrieved documents and context)
    """

    def __init__(self, config: Optional[RAGConfig] = None):
        """
        Initialize the document retrieval tool

        Args:
            config: RAGConfig object with vector store settings
        """
        self.config = config or RAGConfig.from_env()

        # Initialize embeddings
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=self.config.embedding_model_name,
            google_api_key=self.config.google_api_key,
        )

        # Initialize Pinecone
        self.pc = Pinecone(api_key=self.config.pinecone_api_key)
        self.index = self.pc.Index(self.config.pinecone_index)

        # Initialize vector store
        self.vector_store = PineconeVectorStore(
            embedding=self.embeddings,
            index=self.index,
            namespace=self.config.namespace,
        )

    # Base retrieval function
    def simple_retrieval(self, query: str, k: int = 2):
        """Direct retrieval without any generation."""
        try:
            # Direct similarity search
            results = self.vector_store.similarity_search_with_score(
                query, k=k, namespace=self.config.namespace
            )

            formatted_results = []
            for doc, score in results:
                formatted_results.append(
                    {
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "similarity_score": score,
                        "source": doc.metadata.get("source", "Unknown"),
                        "content_length": len(doc.page_content),
                        "word_count": len(doc.page_content.split()),
                    }
                )

            return formatted_results

        except Exception as e:
            print(f"Error during retrieval: {e}")
            return []

    # Main retrieval function
    def retrieve_documents(
        self,
        query: str,
        namespace: Optional[str] = None,
        top_k: Optional[int] = None,
        metadata_filter: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve relevant documents for a query

        Args:
            query: The search query
            namespace: Optional namespace to search in
            top_k: Number of documents to retrieve (default from config)
            metadata_filter: Optional metadata filter for retrieval

        Returns:
            Dictionary containing retrieved documents and metadata
        """
        try:
            # Retrieve relevant documents
            context_docs = self._retrieve_context(
                query,
                namespace=namespace,
                top_k=top_k or self.config.top_k,
                metadata_filter=metadata_filter,
            )

            if not context_docs:
                return {
                    "documents": [],
                    "context": [],
                    "sources": [],
                    "num_results": 0,
                    "query": query,
                }

            # Extract sources and metadata
            sources = self._extract_sources(context_docs)

            # Return raw document content and metadata
            return {
                "documents": context_docs,  # Full Document objects
                "context": [
                    doc.page_content for doc in context_docs
                ],  # Just text content
                "sources": sources,
                "num_results": len(context_docs),
                "query": query,
            }

        except Exception as e:
            logger.error(f"Error in retrieve_documents: {str(e)}")
            return {
                "documents": [],
                "context": [],
                "sources": [],
                "num_results": 0,
                "query": query,
                "error": str(e),
            }

    def _retrieve_context(
        self,
        query: str,
        namespace: Optional[str] = None,
        top_k: int = 4,
        metadata_filter: Optional[Dict[str, Any]] = None,
    ) -> List[Document]:
        """Retrieve relevant context documents"""
        try:
            search_kwargs = {"k": top_k}

            if namespace:
                search_kwargs["namespace"] = namespace

            if metadata_filter:
                search_kwargs["filter"] = metadata_filter

            # Perform similarity search
            retrieved_docs = self.vector_store.similarity_search(query, **search_kwargs)

            logger.info(
                f"Retrieved {len(retrieved_docs)} documents for query: {query[:100]}..."
            )
            return retrieved_docs

        except Exception as e:
            logger.error(f"Error retrieving context: {str(e)}")
            return []

    def retrieve_with_scores(
        self,
        query: str,
        namespace: Optional[str] = None,
        top_k: Optional[int] = None,
        metadata_filter: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve documents with similarity scores

        Args:
            query: The search query
            namespace: Optional namespace to search in
            top_k: Number of documents to retrieve
            metadata_filter: Optional metadata filter

        Returns:
            Dictionary with documents and their similarity scores
        """
        try:
            search_kwargs = {"k": top_k or self.config.top_k}

            if namespace:
                search_kwargs["namespace"] = namespace

            if metadata_filter:
                search_kwargs["filter"] = metadata_filter

            # Perform similarity search with scores
            docs_and_scores = self.vector_store.similarity_search_with_score(
                query, **search_kwargs
            )

            documents = [doc for doc, score in docs_and_scores]
            scores = [score for doc, score in docs_and_scores]
            sources = self._extract_sources(documents)

            return {
                "documents": documents,
                "scores": scores,
                "context": [doc.page_content for doc in documents],
                "sources": sources,
                "num_results": len(documents),
                "query": query,
            }

        except Exception as e:
            logger.error(f"Error in retrieve_with_scores: {str(e)}")
            return {
                "documents": [],
                "scores": [],
                "context": [],
                "sources": [],
                "num_results": 0,
                "query": query,
                "error": str(e),
            }

    def _extract_sources(self, context_docs: List[Document]) -> List[Dict[str, Any]]:
        """Extract source information from context documents"""
        sources = []
        seen_sources = set()

        for doc in context_docs:
            source_url = doc.metadata.get("source", "Unknown")
            source_type = doc.metadata.get("source_type", "unknown")

            if source_url not in seen_sources:
                source_info = {
                    "url": source_url,
                    "type": source_type,
                    "title": doc.metadata.get("title", ""),
                    "file_name": doc.metadata.get("file_name", ""),
                    "indexed_at": doc.metadata.get("indexed_at", ""),
                    "namespace": doc.metadata.get("namespace", ""),
                }
                sources.append(source_info)
                seen_sources.add(source_url)

        return sources

    def search_by_metadata(
        self,
        query: str,
        content_type: Optional[str] = None,
        source_type: Optional[str] = None,
        file_name: Optional[str] = None,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Search with specific metadata filters

        Args:
            query: The search query
            content_type: Filter by content type (e.g., "web", "pdf")
            source_type: Filter by source type
            file_name: Filter by specific file name
            namespace: Filter by namespace

        Returns:
            Retrieved documents with filtered results
        """
        metadata_filter = {}

        if content_type:
            metadata_filter["content_type"] = content_type

        if source_type:
            metadata_filter["source_type"] = source_type

        if file_name:
            metadata_filter["file_name"] = file_name

        return self.retrieve_documents(
            query, namespace=namespace, metadata_filter=metadata_filter
        )

    def batch_queries(self, queries: List[str]) -> List[Dict[str, Any]]:
        """
        Process multiple queries in batch

        Args:
            queries: List of queries to process

        Returns:
            List of retrieval result dictionaries
        """
        results = []

        for query in queries:
            result = self.retrieve_documents(query)
            results.append(result)

        return results

    def get_available_sources(self) -> Dict[str, Any]:
        """
        Get information about available sources in the vector store

        Returns:
            Dictionary with source statistics
        """
        try:
            index_stats = self.index.describe_index_stats()
            return {
                "total_vectors": index_stats.total_vector_count,
                "dimension": index_stats.dimension,
                "namespaces": index_stats.namespaces,
                "index_fullness": index_stats.index_fullness,
            }
        except Exception as e:
            logger.error(f"Error getting source info: {str(e)}")
            return {"error": str(e)}

    def search_by_content_similarity(
        self,
        reference_text: str,
        top_k: Optional[int] = None,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Find documents similar to a reference text

        Args:
            reference_text: Text to find similar documents for
            top_k: Number of similar documents to retrieve
            namespace: Optional namespace to search in

        Returns:
            Similar documents and their metadata
        """
        return self.retrieve_documents(reference_text, namespace=namespace, top_k=top_k)

    def get_document_by_metadata(
        self, metadata_filter: Dict[str, Any], top_k: Optional[int] = None
    ) -> List[Document]:
        """
        Get documents that match specific metadata criteria

        Args:
            metadata_filter: Dictionary of metadata filters
            top_k: Maximum number of documents to return

        Returns:
            List of matching documents
        """
        try:
            # Use a generic query since we're filtering by metadata
            search_kwargs = {"k": top_k or self.config.top_k, "filter": metadata_filter}

            # Use empty query to get documents by metadata only
            retrieved_docs = self.vector_store.similarity_search("", **search_kwargs)

            return retrieved_docs

        except Exception as e:
            logger.error(f"Error retrieving by metadata: {str(e)}")
            return []


# Function tool wrapper for LiveKit integration (retrieval only)
def create_retrieval_function_tool(config: Optional[RAGConfig] = None):
    """
    Create a retrieval function tool that can be used with LiveKit agents

    Args:
        config: Optional RAG configuration

    Returns:
        Function that returns retrieved documents as formatted text
    """
    retrieval_tool = RetrievalTool(config)

    async def document_search(query: str, content_type: Optional[str] = None) -> str:
        """
        Search knowledge base and return relevant document excerpts

        Args:
            query: The search query
            content_type: Optional content type filter ("web", "pdf", etc.)

        Returns:
            Formatted text containing retrieved document excerpts
        """
        try:
            if content_type:
                result = retrieval_tool.search_by_metadata(
                    query, content_type=content_type
                )
            else:
                result = retrieval_tool.retrieve_documents(query)

            if result["num_results"] == 0:
                return f"No relevant documents found for: {query}"

            # Format the retrieved content
            formatted_response = (
                f"Found {result['num_results']} relevant documents for: {query}\n\n"
            )

            for i, (context, source) in enumerate(
                zip(result["context"], result["sources"]), 1
            ):
                formatted_response += f"Document {i}:\n"
                formatted_response += f"Source: {source.get('url', 'Unknown')}\n"
                formatted_response += f"Type: {source.get('type', 'unknown')}\n"
                formatted_response += f"Content: {context[:200]}...\n\n"

            return formatted_response

        except Exception as e:
            logger.error(f"Error in retrieval function tool: {str(e)}")
            return f"I encountered an error while searching for documents: {str(e)}"

    return document_search


"""
Example Usage functions for Standalone Execution
"""

# Sample for Standalone Execution
if __name__ == "__main__":
    # Initialize retrieval tool
    retrieval_tool = RetrievalTool()

    # Test query
    query = "Task Decomposition"
    result = retrieval_tool.retrieve_documents(
        query,
        namespace="slt_about_careers",
    )

    print(f"Query: {query}")
    print(f"Number of results: {result['num_results']}")
    print(f"Sources: {len(result['sources'])}")

    # Print first document content
    if result["context"]:
        print(f"First document: {result['context'][0][:200]}...")

    # Test with scores
    scored_result = retrieval_tool.retrieve_with_scores(
        query,
        namespace="slt_about_careers",
    )
    print(f"Documents with scores: {len(scored_result['scores'])}")
    if scored_result["scores"]:
        print(f"Best score: {scored_result['scores'][0]}")
