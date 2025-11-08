"""
Retrieval Engine for Annex-Reference Linking RAG System.

This module implements the retrieval logic that ensures when any part of a
document is retrieved, its related content (annexes, references) is also
retrieved and presented together as a cohesive unit.
"""

from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict

from document_processor import DocumentChunk
from reference_detector import ReferenceGraph, Reference
from vector_store import VectorStoreManager, EmbeddingGenerator
from config import RetrievalConfig


@dataclass
class RetrievalResult:
    """Represents a retrieval result with context."""

    # Primary chunks (directly retrieved)
    primary_chunks: List[Tuple[DocumentChunk, float]]

    # Referenced chunks (annexes and references)
    referenced_chunks: List[Tuple[DocumentChunk, float]]

    # Referencing chunks (chunks that cite the primary chunks)
    referencing_chunks: List[Tuple[DocumentChunk, float]]

    # Definition chunks (if applicable)
    definition_chunks: List[Tuple[DocumentChunk, float]]

    # Combined context (all chunks together)
    combined_context: str

    # Metadata about the retrieval
    metadata: Dict

    def get_all_chunks(self) -> List[Tuple[DocumentChunk, float]]:
        """Get all chunks combined."""
        all_chunks = []
        all_chunks.extend(self.primary_chunks)
        all_chunks.extend(self.referenced_chunks)
        all_chunks.extend(self.referencing_chunks)
        all_chunks.extend(self.definition_chunks)

        # Remove duplicates based on chunk_id
        seen_ids = set()
        unique_chunks = []
        for chunk, score in all_chunks:
            if chunk.chunk_id not in seen_ids:
                seen_ids.add(chunk.chunk_id)
                unique_chunks.append((chunk, score))

        # Sort by score
        unique_chunks.sort(key=lambda x: x[1], reverse=True)

        return unique_chunks

    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "primary_chunks": [
                {"chunk_id": c.chunk_id, "score": s, "content": c.content[:200] + "..."}
                for c, s in self.primary_chunks
            ],
            "referenced_chunks": [
                {"chunk_id": c.chunk_id, "score": s, "content": c.content[:200] + "..."}
                for c, s in self.referenced_chunks
            ],
            "referencing_chunks": [
                {"chunk_id": c.chunk_id, "score": s, "content": c.content[:200] + "..."}
                for c, s in self.referencing_chunks
            ],
            "definition_chunks": [
                {"chunk_id": c.chunk_id, "score": s, "content": c.content[:200] + "..."}
                for c, s in self.definition_chunks
            ],
            "total_chunks": len(self.get_all_chunks()),
            "combined_context_length": len(self.combined_context),
            "metadata": self.metadata,
        }


class RetrievalEngine:
    """
    Retrieval engine that implements paired content retrieval.

    This ensures that when a document is retrieved, all related content
    (annexes, references, definitions) is also retrieved together.
    """

    def __init__(
        self,
        vector_store_manager: VectorStoreManager,
        config: RetrievalConfig = None,
    ):
        """
        Initialize retrieval engine.

        Args:
            vector_store_manager: Vector store manager
            config: Retrieval configuration
        """
        self.vector_store = vector_store_manager
        self.config = config or RetrievalConfig()
        self.embedding_generator = EmbeddingGenerator(
            self.vector_store.embedding_config
        )

        # Load reference graph
        self.reference_graph = self.vector_store.load_reference_graph()
        if self.reference_graph is None:
            print("Warning: Reference graph not found. Reference expansion disabled.")

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        enable_expansion: Optional[bool] = None,
        include_definitions: Optional[bool] = None,
    ) -> RetrievalResult:
        """
        Retrieve documents with reference expansion.

        Args:
            query: Query string
            top_k: Number of primary chunks to retrieve
            enable_expansion: Whether to expand with references
            include_definitions: Whether to include definitions

        Returns:
            RetrievalResult with all related content
        """
        top_k = top_k or self.config.TOP_K
        enable_expansion = enable_expansion if enable_expansion is not None else self.config.ENABLE_REFERENCE_EXPANSION
        include_definitions = include_definitions if include_definitions is not None else self.config.INCLUDE_DEFINITIONS

        # Step 1: Generate query embedding
        query_embedding = self.embedding_generator.generate_embeddings([query])[0]

        # Step 2: Initial semantic search
        primary_results = self.vector_store.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k,
        )

        # Step 3: Expand with references if enabled
        referenced_chunks = []
        referencing_chunks = []
        definition_chunks = []

        if enable_expansion and self.reference_graph:
            (
                referenced_chunks,
                referencing_chunks,
                definition_chunks
            ) = self._expand_with_references(
                primary_results,
                include_definitions=include_definitions,
            )

        # Step 4: Construct combined context
        combined_context = self._construct_context(
            primary_results,
            referenced_chunks,
            referencing_chunks,
            definition_chunks,
        )

        # Step 5: Create result
        result = RetrievalResult(
            primary_chunks=primary_results,
            referenced_chunks=referenced_chunks,
            referencing_chunks=referencing_chunks,
            definition_chunks=definition_chunks,
            combined_context=combined_context,
            metadata={
                "query": query,
                "top_k": top_k,
                "expansion_enabled": enable_expansion,
                "total_chunks_retrieved": len(primary_results) + len(referenced_chunks) +
                                         len(referencing_chunks) + len(definition_chunks),
            }
        )

        return result

    def _expand_with_references(
        self,
        primary_results: List[Tuple[DocumentChunk, float]],
        include_definitions: bool = True,
    ) -> Tuple[List[Tuple[DocumentChunk, float]], List[Tuple[DocumentChunk, float]], List[Tuple[DocumentChunk, float]]]:
        """
        Expand primary results with referenced and referencing content.

        Args:
            primary_results: Primary retrieved chunks
            include_definitions: Whether to include definitions

        Returns:
            Tuple of (referenced_chunks, referencing_chunks, definition_chunks)
        """
        referenced_chunks = []
        referencing_chunks = []
        definition_chunks = []

        # Track which documents we've already included
        seen_doc_ids = set()
        for chunk, _ in primary_results:
            seen_doc_ids.add(chunk.document_id)

        # Expand each primary chunk
        for chunk, score in primary_results:
            # Get documents this chunk references
            refs_to = self._get_referenced_documents(chunk)

            for ref_doc_id in refs_to:
                if ref_doc_id not in seen_doc_ids:
                    # Retrieve chunks from referenced document
                    ref_chunks = self.vector_store.vector_store.get_by_document_id(ref_doc_id)

                    for ref_chunk in ref_chunks:
                        # Add with adjusted score (referenced content has slightly lower score)
                        adjusted_score = score * 0.8
                        referenced_chunks.append((ref_chunk, adjusted_score))

                    seen_doc_ids.add(ref_doc_id)

            # Get documents that reference this chunk
            refs_from = self._get_referencing_documents(chunk)

            for ref_doc_id in refs_from:
                if ref_doc_id not in seen_doc_ids:
                    # Retrieve chunks from referencing document
                    ref_chunks = self.vector_store.vector_store.get_by_document_id(ref_doc_id)

                    for ref_chunk in ref_chunks:
                        # Add with adjusted score
                        adjusted_score = score * 0.7
                        referencing_chunks.append((ref_chunk, adjusted_score))

                    seen_doc_ids.add(ref_doc_id)

            # Get definitions referenced in this chunk
            if include_definitions:
                def_chunks = self._get_definition_chunks(chunk)
                for def_chunk in def_chunks:
                    if def_chunk.document_id not in seen_doc_ids:
                        definition_chunks.append((def_chunk, score * 0.9))
                        seen_doc_ids.add(def_chunk.document_id)

        return referenced_chunks, referencing_chunks, definition_chunks

    def _get_referenced_documents(self, chunk: DocumentChunk) -> Set[str]:
        """
        Get document IDs that this chunk references.

        Args:
            chunk: Document chunk

        Returns:
            Set of referenced document IDs
        """
        referenced_docs = set()

        # Extract from chunk metadata
        for ref_dict in chunk.references_to:
            ref_type = ref_dict.get('ref_type')
            target = ref_dict.get('target')

            if ref_type == 'schedule_reference' and self.reference_graph:
                # Look up schedule in index
                doc_id = self.reference_graph.schedule_index.get(target)
                if doc_id:
                    referenced_docs.add(doc_id)

            elif ref_type == 'clause_reference' and self.reference_graph:
                # Look up clause in index
                main_clause = target.split('.')[0]
                doc_id = self.reference_graph.clause_index.get(main_clause)
                if doc_id:
                    referenced_docs.add(doc_id)

        return referenced_docs

    def _get_referencing_documents(self, chunk: DocumentChunk) -> Set[str]:
        """
        Get document IDs that reference this chunk.

        Args:
            chunk: Document chunk

        Returns:
            Set of referencing document IDs
        """
        referencing_docs = set()

        # Use reverse references from reference graph
        if self.reference_graph:
            # Check if this chunk's document is referenced by others
            for ref_type in ['schedule_reference', 'clause_reference']:
                target_key = f"{ref_type}:{chunk.section_number or chunk.schedule_number}"
                refs = self.reference_graph.get_references_to(target_key)
                referencing_docs.update(refs)

        # Also check chunk's referenced_by metadata
        if chunk.referenced_by:
            referencing_docs.update(chunk.referenced_by)

        return referencing_docs

    def _get_definition_chunks(self, chunk: DocumentChunk) -> List[DocumentChunk]:
        """
        Get definition chunks for terms used in this chunk.

        Args:
            chunk: Document chunk

        Returns:
            List of definition chunks
        """
        definition_chunks = []

        if not self.reference_graph:
            return definition_chunks

        # Extract definition references from chunk
        for ref_dict in chunk.references_to:
            if ref_dict.get('ref_type') == 'definition_reference':
                term = ref_dict.get('target')

                # Look up definition location
                def_doc_id = self.reference_graph.definition_index.get(term)

                if def_doc_id:
                    # Retrieve chunks from definition document
                    def_doc_chunks = self.vector_store.vector_store.get_by_document_id(def_doc_id)

                    # Find the chunk that actually contains the definition
                    for def_chunk in def_doc_chunks:
                        if term in def_chunk.defined_terms:
                            definition_chunks.append(def_chunk)
                            break

        return definition_chunks

    def _construct_context(
        self,
        primary_chunks: List[Tuple[DocumentChunk, float]],
        referenced_chunks: List[Tuple[DocumentChunk, float]],
        referencing_chunks: List[Tuple[DocumentChunk, float]],
        definition_chunks: List[Tuple[DocumentChunk, float]],
    ) -> str:
        """
        Construct a cohesive context from all retrieved chunks.

        Args:
            primary_chunks: Primary retrieved chunks
            referenced_chunks: Referenced chunks (annexes, etc.)
            referencing_chunks: Chunks that reference the primary chunks
            definition_chunks: Definition chunks

        Returns:
            Combined context string
        """
        context_parts = []

        # Primary content
        if primary_chunks:
            context_parts.append("=== PRIMARY CONTENT ===\n")
            for i, (chunk, score) in enumerate(primary_chunks, 1):
                context_parts.append(
                    f"\n[Primary {i}] (Score: {score:.3f}) "
                    f"[{chunk.document_id}, Section {chunk.section_number or 'N/A'}]\n"
                    f"{chunk.content}\n"
                )

        # Definitions
        if definition_chunks:
            context_parts.append("\n=== RELEVANT DEFINITIONS ===\n")
            for i, (chunk, score) in enumerate(definition_chunks, 1):
                context_parts.append(
                    f"\n[Definition {i}] [{chunk.document_id}]\n"
                    f"{chunk.content}\n"
                )

        # Referenced content (annexes, schedules, etc.)
        if referenced_chunks:
            context_parts.append("\n=== REFERENCED ANNEXES AND CLAUSES ===\n")
            for i, (chunk, score) in enumerate(referenced_chunks, 1):
                annex_label = ""
                if chunk.is_schedule:
                    annex_label = f"Schedule {chunk.schedule_number}"
                else:
                    annex_label = f"Clause {chunk.section_number or 'N/A'}"

                context_parts.append(
                    f"\n[{annex_label}] (Relevance: {score:.3f}) "
                    f"[{chunk.document_id}]\n"
                    f"{chunk.content}\n"
                )

        # Referencing content
        if referencing_chunks:
            context_parts.append("\n=== RELATED REFERENCES (Documents citing this content) ===\n")
            for i, (chunk, score) in enumerate(referencing_chunks, 1):
                context_parts.append(
                    f"\n[Reference {i}] (Relevance: {score:.3f}) "
                    f"[{chunk.document_id}]\n"
                    f"{chunk.content}\n"
                )

        return "\n".join(context_parts)

    def retrieve_by_reference(
        self,
        ref_type: str,
        target: str,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Retrieve chunks by specific reference.

        Args:
            ref_type: Type of reference (clause, schedule, etc.)
            target: Reference target (number, name, etc.)

        Returns:
            List of matching chunks with scores
        """
        results = []

        # Build filter based on reference type
        if ref_type == "schedule" and self.reference_graph:
            doc_id = self.reference_graph.schedule_index.get(target)
            if doc_id:
                chunks = self.vector_store.vector_store.get_by_document_id(doc_id)
                results = [(chunk, 1.0) for chunk in chunks]

        elif ref_type == "clause" and self.reference_graph:
            doc_id = self.reference_graph.clause_index.get(target)
            if doc_id:
                chunks = self.vector_store.vector_store.get_by_document_id(doc_id)
                results = [(chunk, 1.0) for chunk in chunks]

        elif ref_type == "definition" and self.reference_graph:
            doc_id = self.reference_graph.definition_index.get(target)
            if doc_id:
                chunks = self.vector_store.vector_store.get_by_document_id(doc_id)
                # Filter to chunks containing the definition
                results = [
                    (chunk, 1.0) for chunk in chunks
                    if target in chunk.defined_terms
                ]

        return results

    def get_document_references(
        self,
        document_id: str
    ) -> Dict[str, List[str]]:
        """
        Get all references for a specific document.

        Args:
            document_id: Document identifier

        Returns:
            Dictionary with 'references_to' and 'referenced_by' lists
        """
        if not self.reference_graph:
            return {"references_to": [], "referenced_by": []}

        # Get chunks for this document
        chunks = self.vector_store.vector_store.get_by_document_id(document_id)

        references_to = set()
        referenced_by = set()

        for chunk in chunks:
            # Extract references from this chunk
            refs_to = self._get_referenced_documents(chunk)
            references_to.update(refs_to)

            # Get documents that reference this chunk
            refs_from = self._get_referencing_documents(chunk)
            referenced_by.update(refs_from)

        return {
            "references_to": list(references_to),
            "referenced_by": list(referenced_by),
        }
