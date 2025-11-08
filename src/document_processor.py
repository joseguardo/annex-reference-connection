"""
Document Processor for Annex-Reference Linking RAG System.

This module processes documents, extracts references, creates chunks,
and enriches them with metadata for vector store ingestion.
"""

import os
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import hashlib
from pathlib import Path

from reference_detector import ReferenceDetector, Reference, ReferenceGraph
from config import (
    ChunkingConfig,
    MetadataSchema,
    DOCUMENT_CORPUS_PATH,
)


@dataclass
class DocumentChunk:
    """Represents a chunk of a document with metadata."""

    # Unique identifier for this chunk
    chunk_id: str

    # Source document ID
    document_id: str

    # Source file path
    source_file: str

    # Chunk index within the document
    chunk_index: int

    # The actual content
    content: str

    # Start position in original document
    start_position: int

    # End position in original document
    end_position: int

    # Section number (e.g., "1", "5.2", etc.)
    section_number: Optional[str] = None

    # Section title
    section_title: Optional[str] = None

    # Subsection identifier
    subsection: Optional[str] = None

    # Subsection title
    subsection_title: Optional[str] = None

    # Is this chunk from a schedule (annex)?
    is_schedule: bool = False

    # Schedule number if applicable
    schedule_number: Optional[str] = None

    # Is this part of a schedule?
    part_number: Optional[str] = None

    # Is this chunk a definition?
    is_definition: bool = False

    # Defined terms in this chunk
    defined_terms: List[str] = None

    # References found in this chunk
    references_to: List[Dict] = None

    # Other documents that reference this chunk
    referenced_by: List[str] = None

    # Types of references in this chunk
    reference_types: List[str] = None

    # Total count of references
    reference_count: int = 0

    # Is this chunk a table?
    is_table: bool = False

    # Content length
    content_length: int = 0

    # Processing metadata
    processed_date: Optional[str] = None

    def __post_init__(self):
        """Initialize computed fields."""
        if self.defined_terms is None:
            self.defined_terms = []
        if self.references_to is None:
            self.references_to = []
        if self.referenced_by is None:
            self.referenced_by = []
        if self.reference_types is None:
            self.reference_types = []

        self.content_length = len(self.content)

        # Generate chunk ID if not provided
        if not self.chunk_id:
            self.chunk_id = self._generate_chunk_id()

    def _generate_chunk_id(self) -> str:
        """Generate a unique chunk ID based on content and position."""
        content_hash = hashlib.md5(
            f"{self.document_id}:{self.chunk_index}:{self.content[:100]}".encode()
        ).hexdigest()[:12]
        return f"{self.document_id}:chunk_{self.chunk_index}:{content_hash}"

    def to_dict(self) -> Dict:
        """Convert chunk to dictionary for storage."""
        return asdict(self)

    def get_metadata(self) -> Dict:
        """Get metadata dictionary (without content)."""
        data = self.to_dict()
        metadata = {k: v for k, v in data.items() if k != 'content'}
        return metadata


class DocumentProcessor:
    """Processes documents and creates chunks with reference metadata."""

    def __init__(
        self,
        chunking_config: ChunkingConfig = None,
        metadata_schema: MetadataSchema = None,
    ):
        """
        Initialize the document processor.

        Args:
            chunking_config: Configuration for chunking
            metadata_schema: Metadata schema configuration
        """
        self.chunking_config = chunking_config or ChunkingConfig()
        self.metadata_schema = metadata_schema or MetadataSchema()
        self.reference_detector = ReferenceDetector()

    def process_document(
        self,
        file_path: str,
        document_id: Optional[str] = None
    ) -> List[DocumentChunk]:
        """
        Process a single document file.

        Args:
            file_path: Path to the document file
            document_id: Optional document ID (derived from filename if not provided)

        Returns:
            List of document chunks with metadata
        """
        # Read file content
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Derive document ID from filename if not provided
        if document_id is None:
            document_id = self._extract_document_id(file_path)

        # Extract document structure
        structure = self._extract_structure(content, document_id)

        # Detect references
        references = self.reference_detector.detect_all_references(content)

        # Create chunks
        chunks = self._create_chunks(
            content=content,
            document_id=document_id,
            file_path=file_path,
            structure=structure,
            references=references,
        )

        return chunks

    def process_corpus(
        self,
        corpus_path: str = None
    ) -> Tuple[List[DocumentChunk], ReferenceGraph]:
        """
        Process an entire document corpus.

        Args:
            corpus_path: Path to the document corpus directory

        Returns:
            Tuple of (list of chunks, reference graph)
        """
        corpus_path = corpus_path or DOCUMENT_CORPUS_PATH

        # Find all markdown files
        md_files = list(Path(corpus_path).glob("*.md"))

        all_chunks = []
        documents = {}

        # Process each file
        for file_path in md_files:
            file_path_str = str(file_path)
            document_id = self._extract_document_id(file_path_str)

            # Read content for reference graph
            with open(file_path_str, 'r', encoding='utf-8') as f:
                content = f.read()
                documents[document_id] = content

            # Process document
            chunks = self.process_document(file_path_str, document_id)
            all_chunks.extend(chunks)

        # Build reference graph
        reference_graph = self.reference_detector.build_reference_graph(documents)

        # Enrich chunks with reverse references
        all_chunks = self._enrich_with_reverse_references(
            all_chunks,
            reference_graph
        )

        return all_chunks, reference_graph

    def _extract_document_id(self, file_path: str) -> str:
        """Extract document ID from file path."""
        filename = os.path.basename(file_path)
        # Remove .md extension
        doc_id = filename.replace('.md', '')
        return doc_id

    def _extract_structure(
        self,
        content: str,
        document_id: str
    ) -> Dict:
        """
        Extract structural information from document content.

        Args:
            content: Document content
            document_id: Document identifier

        Returns:
            Dictionary with structural information
        """
        structure = {
            "is_schedule": False,
            "schedule_number": None,
            "section_number": None,
            "section_title": None,
            "is_definition": False,
            "part_number": None,
        }

        # Check if this is a schedule
        if 'schedule_' in document_id:
            structure["is_schedule"] = True
            # Extract schedule number
            parts = document_id.split('_')
            if len(parts) > 1 and parts[1].isdigit():
                structure["schedule_number"] = parts[1]

        # Check if this contains a part
        if 'part_' in document_id:
            parts = document_id.split('part_')
            if len(parts) > 1:
                part_num = parts[1].split('_')[0]
                if part_num.isdigit():
                    structure["part_number"] = part_num

        # Extract main section number from filename
        if document_id[0].isdigit() and '_' in document_id:
            structure["section_number"] = document_id.split('_')[0]

        # Extract section title from first heading
        heading_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if heading_match:
            structure["section_title"] = heading_match.group(1).strip()

        # Check if this is a definitions section
        if 'definition' in document_id.lower() or 'interpretation' in document_id.lower():
            structure["is_definition"] = True

        return structure

    def _create_chunks(
        self,
        content: str,
        document_id: str,
        file_path: str,
        structure: Dict,
        references: List[Reference],
    ) -> List[DocumentChunk]:
        """
        Create chunks from document content.

        Args:
            content: Document content
            document_id: Document identifier
            file_path: Source file path
            structure: Document structure information
            references: List of detected references

        Returns:
            List of document chunks
        """
        chunks = []

        # For legal documents, we want to chunk by logical sections
        # while respecting the chunk size limits
        sections = self._split_into_sections(content)

        chunk_index = 0
        position = 0

        for section_content, section_info in sections:
            # If section is too large, split it into smaller chunks
            if len(section_content) > self.chunking_config.MAX_CHUNK_SIZE:
                sub_chunks = self._split_large_section(
                    section_content,
                    self.chunking_config.CHUNK_SIZE,
                    self.chunking_config.CHUNK_OVERLAP,
                )

                for sub_chunk in sub_chunks:
                    chunk = self._create_chunk(
                        content=sub_chunk,
                        document_id=document_id,
                        file_path=file_path,
                        chunk_index=chunk_index,
                        start_position=position,
                        structure=structure,
                        section_info=section_info,
                        all_references=references,
                    )
                    chunks.append(chunk)
                    chunk_index += 1
                    position += len(sub_chunk)
            else:
                # Section is within size limits
                chunk = self._create_chunk(
                    content=section_content,
                    document_id=document_id,
                    file_path=file_path,
                    chunk_index=chunk_index,
                    start_position=position,
                    structure=structure,
                    section_info=section_info,
                    all_references=references,
                )
                chunks.append(chunk)
                chunk_index += 1
                position += len(section_content)

        return chunks

    def _split_into_sections(self, content: str) -> List[Tuple[str, Dict]]:
        """
        Split content into logical sections.

        Returns:
            List of (section_content, section_info) tuples
        """
        sections = []

        # Split by markdown headers
        header_pattern = re.compile(r'^(#{1,3})\s+(.+)$', re.MULTILINE)
        matches = list(header_pattern.finditer(content))

        if not matches:
            # No headers, return whole content as one section
            return [(content, {"subsection": None, "subsection_title": None})]

        # Split content at each header
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(content)

            section_content = content[start:end].strip()
            section_info = {
                "subsection": match.group(2).split()[0] if match.group(2) else None,
                "subsection_title": match.group(2).strip(),
            }

            sections.append((section_content, section_info))

        return sections

    def _split_large_section(
        self,
        content: str,
        chunk_size: int,
        overlap: int
    ) -> List[str]:
        """Split a large section into smaller chunks with overlap."""
        chunks = []
        start = 0

        while start < len(content):
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < len(content):
                # Look for sentence end
                sentence_end = content.rfind('.', start, end)
                if sentence_end > start + chunk_size // 2:
                    end = sentence_end + 1

            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # Move to next chunk with overlap
            start = end - overlap if end < len(content) else end

        return chunks

    def _create_chunk(
        self,
        content: str,
        document_id: str,
        file_path: str,
        chunk_index: int,
        start_position: int,
        structure: Dict,
        section_info: Dict,
        all_references: List[Reference],
    ) -> DocumentChunk:
        """Create a single document chunk with metadata."""
        # Find references within this chunk
        chunk_references = [
            ref for ref in all_references
            if start_position <= ref.position < start_position + len(content)
        ]

        # Extract defined terms if this is a definition section
        defined_terms = []
        if structure.get("is_definition"):
            defined_terms = self._extract_defined_terms(content)

        # Detect if this chunk contains a table
        is_table = '|' in content and content.count('|') > 5

        # Create chunk
        chunk = DocumentChunk(
            chunk_id="",  # Will be auto-generated
            document_id=document_id,
            source_file=file_path,
            chunk_index=chunk_index,
            content=content,
            start_position=start_position,
            end_position=start_position + len(content),
            section_number=structure.get("section_number"),
            section_title=structure.get("section_title"),
            subsection=section_info.get("subsection"),
            subsection_title=section_info.get("subsection_title"),
            is_schedule=structure.get("is_schedule", False),
            schedule_number=structure.get("schedule_number"),
            part_number=structure.get("part_number"),
            is_definition=structure.get("is_definition", False),
            defined_terms=defined_terms,
            references_to=[ref.to_dict() for ref in chunk_references],
            reference_types=list(set(ref.ref_type for ref in chunk_references)),
            reference_count=len(chunk_references),
            is_table=is_table,
        )

        return chunk

    def _extract_defined_terms(self, content: str) -> List[str]:
        """Extract defined terms from definition content."""
        terms = []

        # Pattern: "Term" means...
        pattern = re.compile(r'"([A-Z][^"]+)"\s+means', re.MULTILINE)
        for match in pattern.finditer(content):
            terms.append(match.group(1))

        return terms

    def _enrich_with_reverse_references(
        self,
        chunks: List[DocumentChunk],
        reference_graph: ReferenceGraph
    ) -> List[DocumentChunk]:
        """Enrich chunks with reverse reference information."""
        # Create a mapping from document IDs to chunks
        doc_to_chunks = {}
        for chunk in chunks:
            if chunk.document_id not in doc_to_chunks:
                doc_to_chunks[chunk.document_id] = []
            doc_to_chunks[chunk.document_id].append(chunk)

        # Add reverse references
        for chunk in chunks:
            # Get documents that reference this chunk's document
            for ref_type, target_docs in reference_graph.reverse_references.items():
                # Check if this chunk's document is referenced
                if chunk.document_id in target_docs or \
                   chunk.section_number in target_docs or \
                   chunk.schedule_number in target_docs:
                    chunk.referenced_by.extend(list(target_docs))

            # Remove duplicates
            chunk.referenced_by = list(set(chunk.referenced_by))

        return chunks
