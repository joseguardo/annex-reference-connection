"""
Configuration for the Annex-Reference Linking RAG System.

This module defines patterns, settings, and configurations for detecting
and managing references between documents and annexes.
"""

import re
from typing import Dict, List
from dataclasses import dataclass


@dataclass
class ReferencePatterns:
    """Regular expression patterns for detecting different types of references."""

    # Clause references: "clause 15.2 (Market Disruption)", "clause 5.1", etc.
    CLAUSE_PATTERN = re.compile(
        r'clause\s+(\d+(?:\.\d+)*)\s*(?:\(([^)]+)\))?',
        re.IGNORECASE
    )

    # Schedule references: "schedule 2 (Conditions Precedent)", "schedule 5", etc.
    SCHEDULE_PATTERN = re.compile(
        r'schedule\s+(\d+)\s*(?:\(([^)]+)\))?',
        re.IGNORECASE
    )

    # Part references within schedules: "part 1", "Part 2", etc.
    PART_PATTERN = re.compile(
        r'part\s+(\d+)\s*(?:\(([^)]+)\))?',
        re.IGNORECASE
    )

    # Definition references: terms in quotes that are defined
    DEFINITION_PATTERN = re.compile(
        r'"([A-Z][^"]{1,100})"'
    )

    # Section references: "section 1.1", etc.
    SECTION_PATTERN = re.compile(
        r'section\s+(\d+(?:\.\d+)*)',
        re.IGNORECASE
    )

    # Subsection references: "(a)", "(i)", etc.
    SUBSECTION_PATTERN = re.compile(
        r'\(([a-z]|[ivx]+)\)'
    )

    # "As defined in..." patterns
    AS_DEFINED_PATTERN = re.compile(
        r'as\s+defined\s+in\s+(clause|schedule|section)\s+(\d+(?:\.\d+)*)',
        re.IGNORECASE
    )

    # "Subject to..." patterns (conditional references)
    SUBJECT_TO_PATTERN = re.compile(
        r'subject\s+to\s+(clause|schedule)\s+(\d+(?:\.\d+)*)\s*(?:\(([^)]+)\))?',
        re.IGNORECASE
    )

    # "In accordance with..." patterns
    IN_ACCORDANCE_PATTERN = re.compile(
        r'in\s+accordance\s+with\s+(clause|schedule|section)\s+(\d+(?:\.\d+)*)\s*(?:\(([^)]+)\))?',
        re.IGNORECASE
    )


@dataclass
class ChunkingConfig:
    """Configuration for document chunking strategy."""

    # Chunk size in tokens (legal documents benefit from larger chunks)
    CHUNK_SIZE: int = 1024

    # Overlap between chunks to preserve context
    CHUNK_OVERLAP: int = 200

    # Minimum chunk size
    MIN_CHUNK_SIZE: int = 100

    # Maximum chunk size
    MAX_CHUNK_SIZE: int = 2048

    # Respect section boundaries when chunking
    RESPECT_BOUNDARIES: bool = True

    # Boundary markers (section headers, clause numbers, etc.)
    BOUNDARY_MARKERS: List[str] = None

    def __post_init__(self):
        if self.BOUNDARY_MARKERS is None:
            self.BOUNDARY_MARKERS = [
                r'^#\s+',  # Markdown headers
                r'^\d+\.',  # Numbered clauses
                r'^##\s+',  # Sub-headers
            ]


@dataclass
class EmbeddingConfig:
    """Configuration for embedding generation."""

    # Embedding model to use
    MODEL_NAME: str = "text-embedding-3-large"

    # Embedding provider (openai, huggingface, etc.)
    PROVIDER: str = "openai"

    # Embedding dimensions
    DIMENSIONS: int = 3072

    # Batch size for embedding generation
    BATCH_SIZE: int = 100

    # Alternative open-source model
    ALTERNATIVE_MODEL: str = "intfloat/e5-large-v2"


@dataclass
class VectorStoreConfig:
    """Configuration for vector database."""

    # Vector store type (pinecone, chroma, faiss, qdrant)
    STORE_TYPE: str = "chroma"

    # Collection/index name
    COLLECTION_NAME: str = "legal_documents_with_references"

    # Distance metric (cosine, euclidean, dot)
    DISTANCE_METRIC: str = "cosine"

    # Enable metadata filtering
    ENABLE_FILTERING: bool = True

    # Persist directory for local vector stores
    PERSIST_DIRECTORY: str = "./vector_store"


@dataclass
class RetrievalConfig:
    """Configuration for retrieval pipeline."""

    # Number of chunks to retrieve in initial search
    TOP_K: int = 5

    # Number of expanded chunks to include (with references)
    EXPANDED_K: int = 10

    # Enable reference expansion
    ENABLE_REFERENCE_EXPANSION: bool = True

    # Maximum depth for reference expansion (prevent infinite loops)
    MAX_EXPANSION_DEPTH: int = 2

    # Include definitions in retrieval
    INCLUDE_DEFINITIONS: bool = True

    # Reranking strategy (none, cross-encoder, llm)
    RERANKING_STRATEGY: str = "cross-encoder"

    # Hybrid search weight (0.0 = semantic only, 1.0 = keyword only)
    HYBRID_ALPHA: float = 0.5


@dataclass
class MetadataSchema:
    """Schema for document metadata."""

    # Required fields
    REQUIRED_FIELDS: List[str] = None

    # Optional fields
    OPTIONAL_FIELDS: List[str] = None

    def __post_init__(self):
        if self.REQUIRED_FIELDS is None:
            self.REQUIRED_FIELDS = [
                "document_id",
                "source_file",
                "chunk_index",
                "content",
                "section_number",
            ]

        if self.OPTIONAL_FIELDS is None:
            self.OPTIONAL_FIELDS = [
                "section_title",
                "subsection",
                "subsection_title",
                "is_schedule",
                "schedule_number",
                "is_definition",
                "defined_terms",
                "references_to",
                "referenced_by",
                "reference_types",
                "reference_count",
                "page_number",
                "is_table",
                "confidence_score",
            ]


# Default configurations
DEFAULT_PATTERNS = ReferencePatterns()
DEFAULT_CHUNKING = ChunkingConfig()
DEFAULT_EMBEDDING = EmbeddingConfig()
DEFAULT_VECTOR_STORE = VectorStoreConfig()
DEFAULT_RETRIEVAL = RetrievalConfig()
DEFAULT_METADATA = MetadataSchema()


# Document corpus path
DOCUMENT_CORPUS_PATH = "/home/user/annex-reference-connection/Senior Facilities Agreement [Execution version](212684405_1) (1)_llamaparse"


# Reference types
REFERENCE_TYPES = {
    "clause": "clause_reference",
    "schedule": "schedule_reference",
    "part": "part_reference",
    "definition": "definition_reference",
    "section": "section_reference",
    "conditional": "conditional_reference",
    "procedural": "procedural_reference",
}


# Priority scores for different reference types
REFERENCE_PRIORITY = {
    "schedule_reference": 1.0,  # Highest priority (annexes)
    "clause_reference": 0.9,
    "definition_reference": 0.8,
    "conditional_reference": 0.7,
    "procedural_reference": 0.6,
    "section_reference": 0.5,
}
