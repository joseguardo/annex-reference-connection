"""
Vector Store Manager for Annex-Reference Linking RAG System.

This module manages the vector database and provides functionality
for storing and retrieving documents with reference metadata.
"""

import os
import json
from typing import List, Dict, Optional, Any, Tuple
from abc import ABC, abstractmethod
import numpy as np

try:
    import chromadb
    from chromadb.config import Settings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from document_processor import DocumentChunk
from reference_detector import ReferenceGraph
from config import VectorStoreConfig, EmbeddingConfig


class EmbeddingGenerator:
    """Generates embeddings for text content."""

    def __init__(self, config: EmbeddingConfig = None):
        """
        Initialize embedding generator.

        Args:
            config: Embedding configuration
        """
        self.config = config or EmbeddingConfig()

    def generate_embeddings(
        self,
        texts: List[str],
        batch_size: Optional[int] = None
    ) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings
            batch_size: Batch size for processing

        Returns:
            List of embedding vectors
        """
        batch_size = batch_size or self.config.BATCH_SIZE

        if self.config.PROVIDER == "openai":
            return self._generate_openai_embeddings(texts, batch_size)
        elif self.config.PROVIDER == "huggingface":
            return self._generate_huggingface_embeddings(texts, batch_size)
        else:
            # Fallback to simple embeddings for testing
            return self._generate_simple_embeddings(texts)

    def _generate_openai_embeddings(
        self,
        texts: List[str],
        batch_size: int
    ) -> List[List[float]]:
        """Generate embeddings using OpenAI API."""
        if not OPENAI_AVAILABLE:
            raise ImportError("openai package not installed. Install with: pip install openai")

        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        embeddings = []

        # Process in batches
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            response = client.embeddings.create(
                model=self.config.MODEL_NAME,
                input=batch,
            )

            batch_embeddings = [item.embedding for item in response.data]
            embeddings.extend(batch_embeddings)

        return embeddings

    def _generate_huggingface_embeddings(
        self,
        texts: List[str],
        batch_size: int
    ) -> List[List[float]]:
        """Generate embeddings using HuggingFace models."""
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ImportError(
                "sentence-transformers package not installed. "
                "Install with: pip install sentence-transformers"
            )

        model = SentenceTransformer(self.config.ALTERNATIVE_MODEL)
        embeddings = model.encode(texts, batch_size=batch_size, show_progress_bar=True)
        return embeddings.tolist()

    def _generate_simple_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate simple hash-based embeddings for testing.
        NOT for production use.
        """
        embeddings = []
        for text in texts:
            # Simple hash-based embedding (for demo purposes only)
            hash_val = hash(text)
            np.random.seed(hash_val % (2**32))
            embedding = np.random.randn(384).tolist()  # 384-dim vector
            embeddings.append(embedding)
        return embeddings


class VectorStoreBase(ABC):
    """Abstract base class for vector stores."""

    @abstractmethod
    def add_documents(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]]
    ) -> None:
        """Add documents to the vector store."""
        pass

    @abstractmethod
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict] = None
    ) -> List[Tuple[DocumentChunk, float]]:
        """Search for similar documents."""
        pass

    @abstractmethod
    def get_by_id(self, chunk_id: str) -> Optional[DocumentChunk]:
        """Get a document by its ID."""
        pass

    @abstractmethod
    def delete_collection(self) -> None:
        """Delete the entire collection."""
        pass


class ChromaVectorStore(VectorStoreBase):
    """ChromaDB-based vector store implementation."""

    def __init__(self, config: VectorStoreConfig = None):
        """
        Initialize ChromaDB vector store.

        Args:
            config: Vector store configuration
        """
        if not CHROMA_AVAILABLE:
            raise ImportError(
                "chromadb package not installed. Install with: pip install chromadb"
            )

        self.config = config or VectorStoreConfig()

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=self.config.PERSIST_DIRECTORY,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.config.COLLECTION_NAME,
            metadata={"hnsw:space": self.config.DISTANCE_METRIC}
        )

        # Cache for chunk retrieval
        self._chunk_cache = {}

    def add_documents(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]]
    ) -> None:
        """
        Add documents to ChromaDB.

        Args:
            chunks: List of document chunks
            embeddings: List of embedding vectors
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")

        # Prepare data for ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        documents = [chunk.content for chunk in chunks]
        metadatas = [self._prepare_metadata(chunk) for chunk in chunks]

        # Add to collection in batches
        batch_size = 100
        for i in range(0, len(chunks), batch_size):
            end_idx = min(i + batch_size, len(chunks))

            self.collection.add(
                ids=ids[i:end_idx],
                embeddings=embeddings[i:end_idx],
                documents=documents[i:end_idx],
                metadatas=metadatas[i:end_idx],
            )

            # Update cache
            for chunk in chunks[i:end_idx]:
                self._chunk_cache[chunk.chunk_id] = chunk

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict] = None
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Search for similar documents.

        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            filter_dict: Metadata filters

        Returns:
            List of (chunk, score) tuples
        """
        # Prepare where clause from filter_dict
        where = filter_dict if filter_dict else None

        # Query ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
        )

        # Convert results to chunks
        chunks_with_scores = []

        if results['ids'] and results['ids'][0]:
            for i, chunk_id in enumerate(results['ids'][0]):
                # Try to get from cache
                chunk = self._chunk_cache.get(chunk_id)

                if chunk is None:
                    # Reconstruct chunk from stored data
                    chunk = self._reconstruct_chunk(
                        chunk_id=chunk_id,
                        document=results['documents'][0][i],
                        metadata=results['metadatas'][0][i]
                    )

                score = 1.0 - results['distances'][0][i]  # Convert distance to similarity
                chunks_with_scores.append((chunk, score))

        return chunks_with_scores

    def get_by_id(self, chunk_id: str) -> Optional[DocumentChunk]:
        """
        Get a document by its ID.

        Args:
            chunk_id: Chunk identifier

        Returns:
            DocumentChunk if found, None otherwise
        """
        # Check cache first
        if chunk_id in self._chunk_cache:
            return self._chunk_cache[chunk_id]

        # Query ChromaDB
        try:
            results = self.collection.get(ids=[chunk_id])

            if results['ids']:
                chunk = self._reconstruct_chunk(
                    chunk_id=results['ids'][0],
                    document=results['documents'][0],
                    metadata=results['metadatas'][0]
                )
                self._chunk_cache[chunk_id] = chunk
                return chunk
        except Exception:
            pass

        return None

    def get_by_document_id(self, document_id: str) -> List[DocumentChunk]:
        """
        Get all chunks for a specific document.

        Args:
            document_id: Document identifier

        Returns:
            List of document chunks
        """
        results = self.collection.get(
            where={"document_id": document_id}
        )

        chunks = []
        if results['ids']:
            for i, chunk_id in enumerate(results['ids']):
                chunk = self._reconstruct_chunk(
                    chunk_id=chunk_id,
                    document=results['documents'][i],
                    metadata=results['metadatas'][i]
                )
                chunks.append(chunk)

        return chunks

    def delete_collection(self) -> None:
        """Delete the entire collection."""
        self.client.delete_collection(name=self.config.COLLECTION_NAME)
        self._chunk_cache.clear()

    def _prepare_metadata(self, chunk: DocumentChunk) -> Dict:
        """Prepare metadata for storage in ChromaDB."""
        metadata = chunk.get_metadata()

        # ChromaDB has limitations on metadata types
        # Convert complex types to JSON strings
        if metadata.get('references_to'):
            metadata['references_to'] = json.dumps(metadata['references_to'])
        if metadata.get('referenced_by'):
            metadata['referenced_by'] = json.dumps(metadata['referenced_by'])
        if metadata.get('reference_types'):
            metadata['reference_types'] = json.dumps(metadata['reference_types'])
        if metadata.get('defined_terms'):
            metadata['defined_terms'] = json.dumps(metadata['defined_terms'])

        # Remove None values
        metadata = {k: v for k, v in metadata.items() if v is not None}

        return metadata

    def _reconstruct_chunk(
        self,
        chunk_id: str,
        document: str,
        metadata: Dict
    ) -> DocumentChunk:
        """Reconstruct a DocumentChunk from stored data."""
        # Parse JSON fields back
        if 'references_to' in metadata and isinstance(metadata['references_to'], str):
            metadata['references_to'] = json.loads(metadata['references_to'])
        if 'referenced_by' in metadata and isinstance(metadata['referenced_by'], str):
            metadata['referenced_by'] = json.loads(metadata['referenced_by'])
        if 'reference_types' in metadata and isinstance(metadata['reference_types'], str):
            metadata['reference_types'] = json.loads(metadata['reference_types'])
        if 'defined_terms' in metadata and isinstance(metadata['defined_terms'], str):
            metadata['defined_terms'] = json.loads(metadata['defined_terms'])

        # Create chunk
        chunk = DocumentChunk(
            chunk_id=chunk_id,
            content=document,
            **metadata
        )

        return chunk


class VectorStoreManager:
    """High-level manager for vector store operations."""

    def __init__(
        self,
        vector_store_config: VectorStoreConfig = None,
        embedding_config: EmbeddingConfig = None,
    ):
        """
        Initialize vector store manager.

        Args:
            vector_store_config: Vector store configuration
            embedding_config: Embedding configuration
        """
        self.vector_store_config = vector_store_config or VectorStoreConfig()
        self.embedding_config = embedding_config or EmbeddingConfig()

        # Initialize components
        self.embedding_generator = EmbeddingGenerator(self.embedding_config)
        self.vector_store = self._create_vector_store()

        # Reference graph (loaded separately)
        self.reference_graph: Optional[ReferenceGraph] = None

    def _create_vector_store(self) -> VectorStoreBase:
        """Create vector store based on configuration."""
        if self.vector_store_config.STORE_TYPE == "chroma":
            return ChromaVectorStore(self.vector_store_config)
        else:
            raise ValueError(f"Unsupported vector store type: {self.vector_store_config.STORE_TYPE}")

    def ingest_documents(
        self,
        chunks: List[DocumentChunk],
        reference_graph: ReferenceGraph = None
    ) -> None:
        """
        Ingest documents into vector store.

        Args:
            chunks: List of document chunks
            reference_graph: Reference graph for the documents
        """
        print(f"Generating embeddings for {len(chunks)} chunks...")

        # Generate embeddings
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embedding_generator.generate_embeddings(texts)

        print(f"Adding {len(chunks)} chunks to vector store...")

        # Add to vector store
        self.vector_store.add_documents(chunks, embeddings)

        # Store reference graph
        if reference_graph:
            self.reference_graph = reference_graph
            self._save_reference_graph(reference_graph)

        print("Ingestion complete!")

    def _save_reference_graph(self, reference_graph: ReferenceGraph) -> None:
        """Save reference graph to disk."""
        graph_path = os.path.join(
            self.vector_store_config.PERSIST_DIRECTORY,
            "reference_graph.json"
        )

        os.makedirs(self.vector_store_config.PERSIST_DIRECTORY, exist_ok=True)

        with open(graph_path, 'w', encoding='utf-8') as f:
            json.dump(reference_graph.to_dict(), f, indent=2)

    def load_reference_graph(self) -> Optional[ReferenceGraph]:
        """Load reference graph from disk."""
        graph_path = os.path.join(
            self.vector_store_config.PERSIST_DIRECTORY,
            "reference_graph.json"
        )

        if not os.path.exists(graph_path):
            return None

        with open(graph_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Reconstruct reference graph
        from reference_detector import Reference

        graph = ReferenceGraph()

        # Restore references
        for source_id, refs_data in data.get('references', {}).items():
            for ref_data in refs_data:
                ref = Reference(**ref_data)
                graph.add_reference(source_id, ref)

        # Restore indices
        graph.definition_index = data.get('definition_index', {})
        graph.schedule_index = data.get('schedule_index', {})
        graph.clause_index = data.get('clause_index', {})

        self.reference_graph = graph
        return graph
