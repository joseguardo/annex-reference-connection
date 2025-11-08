"""
Main Pipeline for Annex-Reference Linking RAG System.

This script orchestrates the entire pipeline: document processing,
reference detection, vector store ingestion, and retrieval.
"""

import os
import sys
import argparse
from typing import Optional
import json

from document_processor import DocumentProcessor
from reference_detector import ReferenceDetector
from vector_store import VectorStoreManager
from retrieval_engine import RetrievalEngine
from config import (
    ChunkingConfig,
    EmbeddingConfig,
    VectorStoreConfig,
    RetrievalConfig,
    DOCUMENT_CORPUS_PATH,
)


class AnnexReferenceRAGPipeline:
    """
    Complete RAG pipeline with annex-reference linking.

    This pipeline:
    1. Processes documents and detects references
    2. Creates chunks with metadata
    3. Generates embeddings
    4. Stores in vector database
    5. Provides retrieval with automatic reference expansion
    """

    def __init__(
        self,
        corpus_path: str = DOCUMENT_CORPUS_PATH,
        chunking_config: Optional[ChunkingConfig] = None,
        embedding_config: Optional[EmbeddingConfig] = None,
        vector_store_config: Optional[VectorStoreConfig] = None,
        retrieval_config: Optional[RetrievalConfig] = None,
    ):
        """
        Initialize the RAG pipeline.

        Args:
            corpus_path: Path to document corpus
            chunking_config: Chunking configuration
            embedding_config: Embedding configuration
            vector_store_config: Vector store configuration
            retrieval_config: Retrieval configuration
        """
        self.corpus_path = corpus_path
        self.chunking_config = chunking_config or ChunkingConfig()
        self.embedding_config = embedding_config or EmbeddingConfig()
        self.vector_store_config = vector_store_config or VectorStoreConfig()
        self.retrieval_config = retrieval_config or RetrievalConfig()

        # Initialize components
        self.document_processor = DocumentProcessor(
            chunking_config=self.chunking_config
        )
        self.vector_store_manager = VectorStoreManager(
            vector_store_config=self.vector_store_config,
            embedding_config=self.embedding_config,
        )
        self.retrieval_engine: Optional[RetrievalEngine] = None

    def ingest_corpus(self) -> None:
        """
        Process and ingest the entire document corpus.

        This includes:
        1. Processing all documents
        2. Detecting references
        3. Building reference graph
        4. Generating embeddings
        5. Storing in vector database
        """
        print("=" * 80)
        print("ANNEX-REFERENCE LINKING RAG SYSTEM - INGESTION")
        print("=" * 80)

        print(f"\nProcessing corpus from: {self.corpus_path}")

        # Process corpus
        print("\n[1/4] Processing documents and detecting references...")
        chunks, reference_graph = self.document_processor.process_corpus(
            self.corpus_path
        )

        print(f"  ✓ Processed {len(chunks)} chunks from corpus")
        print(f"  ✓ Built reference graph with {len(reference_graph.references)} documents")
        print(f"  ✓ Indexed {len(reference_graph.definition_index)} definitions")
        print(f"  ✓ Indexed {len(reference_graph.schedule_index)} schedules")
        print(f"  ✓ Indexed {len(reference_graph.clause_index)} clauses")

        # Display reference statistics
        total_refs = sum(len(refs) for refs in reference_graph.references.values())
        print(f"  ✓ Detected {total_refs} total references")

        # Ingest into vector store
        print("\n[2/4] Ingesting into vector store...")
        self.vector_store_manager.ingest_documents(chunks, reference_graph)

        print("\n[3/4] Initializing retrieval engine...")
        self.retrieval_engine = RetrievalEngine(
            vector_store_manager=self.vector_store_manager,
            config=self.retrieval_config,
        )

        print("\n[4/4] Saving reference graph...")
        print("\n✓ Ingestion complete!")
        print("=" * 80)

    def query(
        self,
        query: str,
        top_k: Optional[int] = None,
        enable_expansion: bool = True,
        verbose: bool = True,
    ):
        """
        Query the RAG system.

        Args:
            query: Query string
            top_k: Number of results
            enable_expansion: Enable reference expansion
            verbose: Print detailed results

        Returns:
            RetrievalResult
        """
        if self.retrieval_engine is None:
            # Try to initialize from existing vector store
            self.retrieval_engine = RetrievalEngine(
                vector_store_manager=self.vector_store_manager,
                config=self.retrieval_config,
            )

        if verbose:
            print("\n" + "=" * 80)
            print(f"QUERY: {query}")
            print("=" * 80)

        # Retrieve
        result = self.retrieval_engine.retrieve(
            query=query,
            top_k=top_k,
            enable_expansion=enable_expansion,
        )

        if verbose:
            self._print_results(result)

        return result

    def _print_results(self, result):
        """Print retrieval results in a formatted way."""
        print(f"\n📊 RETRIEVAL SUMMARY")
        print(f"  • Primary chunks: {len(result.primary_chunks)}")
        print(f"  • Referenced chunks (annexes): {len(result.referenced_chunks)}")
        print(f"  • Referencing chunks: {len(result.referencing_chunks)}")
        print(f"  • Definition chunks: {len(result.definition_chunks)}")
        print(f"  • Total chunks: {len(result.get_all_chunks())}")
        print(f"  • Context length: {len(result.combined_context)} characters")

        # Print primary chunks
        if result.primary_chunks:
            print(f"\n📄 PRIMARY RESULTS:")
            for i, (chunk, score) in enumerate(result.primary_chunks, 1):
                print(f"\n  [{i}] Score: {score:.3f} | {chunk.document_id}")
                print(f"      Section: {chunk.section_number or 'N/A'} | {chunk.section_title or 'N/A'}")
                print(f"      Content: {chunk.content[:150]}...")
                if chunk.references_to:
                    print(f"      References: {len(chunk.references_to)} items")

        # Print referenced annexes
        if result.referenced_chunks:
            print(f"\n📎 REFERENCED ANNEXES & CLAUSES:")
            for i, (chunk, score) in enumerate(result.referenced_chunks[:3], 1):
                annex_type = "Schedule" if chunk.is_schedule else "Clause"
                number = chunk.schedule_number or chunk.section_number or "N/A"
                print(f"\n  [{i}] {annex_type} {number} | Relevance: {score:.3f}")
                print(f"      {chunk.document_id}")
                print(f"      Content: {chunk.content[:150]}...")

        # Print definitions
        if result.definition_chunks:
            print(f"\n📖 RELEVANT DEFINITIONS:")
            for i, (chunk, score) in enumerate(result.definition_chunks[:3], 1):
                print(f"\n  [{i}] {chunk.document_id}")
                if chunk.defined_terms:
                    print(f"      Terms: {', '.join(chunk.defined_terms[:5])}")
                print(f"      Content: {chunk.content[:150]}...")

        print("\n" + "=" * 80)

    def get_reference_graph_stats(self):
        """Display reference graph statistics."""
        if self.retrieval_engine and self.retrieval_engine.reference_graph:
            graph = self.retrieval_engine.reference_graph

            print("\n" + "=" * 80)
            print("REFERENCE GRAPH STATISTICS")
            print("=" * 80)

            print(f"\n📊 Documents: {len(graph.references)}")
            print(f"📊 Total References: {sum(len(refs) for refs in graph.references.values())}")
            print(f"📊 Definitions: {len(graph.definition_index)}")
            print(f"📊 Schedules: {len(graph.schedule_index)}")
            print(f"📊 Clauses: {len(graph.clause_index)}")

            # Most referenced documents
            ref_counts = {
                doc_id: len(sources)
                for doc_id, sources in graph.reverse_references.items()
            }

            if ref_counts:
                print(f"\n📌 Most Referenced:")
                top_refs = sorted(ref_counts.items(), key=lambda x: x[1], reverse=True)[:5]
                for ref_id, count in top_refs:
                    print(f"  • {ref_id}: {count} references")

            print("=" * 80)


def main():
    """Main entry point for the pipeline."""
    parser = argparse.ArgumentParser(
        description="Annex-Reference Linking RAG System"
    )

    parser.add_argument(
        "--mode",
        choices=["ingest", "query", "stats"],
        required=True,
        help="Operation mode: ingest corpus, query, or show stats"
    )

    parser.add_argument(
        "--query",
        type=str,
        help="Query string (for query mode)"
    )

    parser.add_argument(
        "--corpus-path",
        type=str,
        default=DOCUMENT_CORPUS_PATH,
        help="Path to document corpus"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of results to retrieve"
    )

    parser.add_argument(
        "--no-expansion",
        action="store_true",
        help="Disable reference expansion"
    )

    parser.add_argument(
        "--embedding-provider",
        choices=["openai", "huggingface", "simple"],
        default="simple",
        help="Embedding provider to use"
    )

    args = parser.parse_args()

    # Configure embedding provider
    embedding_config = EmbeddingConfig()
    embedding_config.PROVIDER = args.embedding_provider

    # Initialize pipeline
    pipeline = AnnexReferenceRAGPipeline(
        corpus_path=args.corpus_path,
        embedding_config=embedding_config,
    )

    # Execute based on mode
    if args.mode == "ingest":
        pipeline.ingest_corpus()

    elif args.mode == "query":
        if not args.query:
            print("Error: --query required for query mode")
            sys.exit(1)

        result = pipeline.query(
            query=args.query,
            top_k=args.top_k,
            enable_expansion=not args.no_expansion,
        )

    elif args.mode == "stats":
        # Load existing vector store
        pipeline.retrieval_engine = RetrievalEngine(
            vector_store_manager=pipeline.vector_store_manager,
            config=pipeline.retrieval_config,
        )
        pipeline.get_reference_graph_stats()


if __name__ == "__main__":
    main()
