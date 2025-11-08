"""
Annex-Reference Linking RAG System

A comprehensive RAG system that automatically detects, links, and retrieves
documents with their associated annexes and references.
"""

from .config import (
    ReferencePatterns,
    ChunkingConfig,
    EmbeddingConfig,
    VectorStoreConfig,
    RetrievalConfig,
    MetadataSchema,
)

from .reference_detector import (
    Reference,
    ReferenceGraph,
    ReferenceDetector,
)

from .document_processor import (
    DocumentChunk,
    DocumentProcessor,
)

from .vector_store import (
    EmbeddingGenerator,
    VectorStoreManager,
    ChromaVectorStore,
)

from .retrieval_engine import (
    RetrievalResult,
    RetrievalEngine,
)

from .main import AnnexReferenceRAGPipeline

__version__ = "1.0.0"

__all__ = [
    # Configuration
    "ReferencePatterns",
    "ChunkingConfig",
    "EmbeddingConfig",
    "VectorStoreConfig",
    "RetrievalConfig",
    "MetadataSchema",

    # Reference Detection
    "Reference",
    "ReferenceGraph",
    "ReferenceDetector",

    # Document Processing
    "DocumentChunk",
    "DocumentProcessor",

    # Vector Store
    "EmbeddingGenerator",
    "VectorStoreManager",
    "ChromaVectorStore",

    # Retrieval
    "RetrievalResult",
    "RetrievalEngine",

    # Main Pipeline
    "AnnexReferenceRAGPipeline",
]
