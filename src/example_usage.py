"""
Example usage of the Annex-Reference Linking RAG System.

This script demonstrates how to use the system for various tasks.
"""

from main import AnnexReferenceRAGPipeline
from config import EmbeddingConfig


def example_1_basic_query():
    """Example 1: Basic query with reference expansion."""
    print("\n" + "=" * 80)
    print("EXAMPLE 1: Basic Query with Reference Expansion")
    print("=" * 80)

    # Initialize pipeline (assumes data is already ingested)
    pipeline = AnnexReferenceRAGPipeline()

    # Query about conditions precedent
    query = "What are the conditions precedent for initial utilisation?"

    result = pipeline.query(
        query=query,
        top_k=3,
        enable_expansion=True,
    )

    print("\n✓ Note: The system automatically retrieved:")
    print("  - The main clause discussing conditions precedent")
    print("  - Schedule 2 (Conditions Precedent) which is referenced")
    print("  - Related definitions")
    print("  - All presented as a cohesive unit!")


def example_2_schedule_query():
    """Example 2: Query that requires an annex (schedule)."""
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Query Requiring Annex Retrieval")
    print("=" * 80)

    pipeline = AnnexReferenceRAGPipeline()

    # Query about timetables
    query = "What are the specified times for loan drawdown?"

    result = pipeline.query(
        query=query,
        top_k=3,
        enable_expansion=True,
    )

    print("\n✓ Note: The system automatically retrieved:")
    print("  - Main clause references to timetables")
    print("  - Schedule 9 (Timetables) with actual timing details")
    print("  - Both the reference AND the annex together!")


def example_3_definition_lookup():
    """Example 3: Query requiring definition resolution."""
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Definition Resolution")
    print("=" * 80)

    pipeline = AnnexReferenceRAGPipeline()

    # Query using a defined term
    query = "What is an Acceptable Bank?"

    result = pipeline.query(
        query=query,
        top_k=3,
        enable_expansion=True,
    )

    print("\n✓ Note: The system automatically retrieved:")
    print("  - The definition from Clause 1 (Definitions)")
    print("  - Places where 'Acceptable Bank' is used")
    print("  - Related context for understanding the term!")


def example_4_comparison():
    """Example 4: Compare retrieval with and without expansion."""
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Comparison - With vs Without Reference Expansion")
    print("=" * 80)

    pipeline = AnnexReferenceRAGPipeline()

    query = "What happens if there's a market disruption?"

    # Without expansion
    print("\n--- WITHOUT Reference Expansion ---")
    result_no_expansion = pipeline.query(
        query=query,
        top_k=3,
        enable_expansion=False,
        verbose=True,
    )

    # With expansion
    print("\n--- WITH Reference Expansion ---")
    result_with_expansion = pipeline.query(
        query=query,
        top_k=3,
        enable_expansion=True,
        verbose=True,
    )

    print("\n✓ Comparison:")
    print(f"  Without expansion: {len(result_no_expansion.get_all_chunks())} chunks")
    print(f"  With expansion: {len(result_with_expansion.get_all_chunks())} chunks")
    print(f"  Additional context: {len(result_with_expansion.referenced_chunks)} referenced chunks")


def example_5_direct_reference_lookup():
    """Example 5: Direct lookup by reference."""
    print("\n" + "=" * 80)
    print("EXAMPLE 5: Direct Reference Lookup")
    print("=" * 80)

    pipeline = AnnexReferenceRAGPipeline()

    # Initialize retrieval engine
    from retrieval_engine import RetrievalEngine
    engine = RetrievalEngine(
        vector_store_manager=pipeline.vector_store_manager,
        config=pipeline.retrieval_config,
    )

    # Look up a specific schedule
    print("\nLooking up Schedule 2 (Conditions Precedent)...")
    results = engine.retrieve_by_reference(
        ref_type="schedule",
        target="2"
    )

    print(f"\n✓ Retrieved {len(results)} chunks from Schedule 2")
    if results:
        chunk, score = results[0]
        print(f"\n  Document: {chunk.document_id}")
        print(f"  Schedule: {chunk.schedule_number}")
        print(f"  Content preview: {chunk.content[:200]}...")


def example_6_document_reference_analysis():
    """Example 6: Analyze references for a specific document."""
    print("\n" + "=" * 80)
    print("EXAMPLE 6: Document Reference Analysis")
    print("=" * 80)

    pipeline = AnnexReferenceRAGPipeline()

    # Initialize retrieval engine
    from retrieval_engine import RetrievalEngine
    engine = RetrievalEngine(
        vector_store_manager=pipeline.vector_store_manager,
        config=pipeline.retrieval_config,
    )

    # Analyze a specific document
    doc_id = "5_conditions_of_utilisation"

    print(f"\nAnalyzing references for: {doc_id}")
    refs = engine.get_document_references(doc_id)

    print(f"\n✓ This document references {len(refs['references_to'])} other documents:")
    for ref_doc in refs['references_to'][:5]:
        print(f"  → {ref_doc}")

    print(f"\n✓ This document is referenced by {len(refs['referenced_by'])} other documents:")
    for ref_doc in refs['referenced_by'][:5]:
        print(f"  ← {ref_doc}")


def example_7_full_pipeline():
    """Example 7: Complete pipeline from ingestion to retrieval."""
    print("\n" + "=" * 80)
    print("EXAMPLE 7: Complete Pipeline (Ingestion + Retrieval)")
    print("=" * 80)

    # Configure to use simple embeddings for demo
    embedding_config = EmbeddingConfig()
    embedding_config.PROVIDER = "simple"  # Use simple embeddings for demo

    # Initialize pipeline
    pipeline = AnnexReferenceRAGPipeline(
        embedding_config=embedding_config,
    )

    # Step 1: Ingest corpus
    print("\nStep 1: Ingesting corpus...")
    pipeline.ingest_corpus()

    # Step 2: Show statistics
    print("\nStep 2: Reference graph statistics...")
    pipeline.get_reference_graph_stats()

    # Step 3: Perform query
    print("\nStep 3: Performing query...")
    result = pipeline.query(
        query="What are the financial covenants?",
        top_k=3,
        enable_expansion=True,
    )

    print("\n✓ Complete pipeline executed successfully!")


def main():
    """Run all examples."""
    print("\n" + "=" * 80)
    print("ANNEX-REFERENCE LINKING RAG SYSTEM - EXAMPLES")
    print("=" * 80)

    print("\nThese examples demonstrate the key features:")
    print("1. Basic query with automatic reference expansion")
    print("2. Automatic annex (schedule) retrieval")
    print("3. Definition resolution")
    print("4. Comparison with/without expansion")
    print("5. Direct reference lookup")
    print("6. Document reference analysis")
    print("7. Complete pipeline demonstration")

    print("\n" + "=" * 80)
    print("Running Example 7: Complete Pipeline")
    print("=" * 80)

    # Run the complete pipeline example
    example_7_full_pipeline()

    print("\n" + "=" * 80)
    print("To run other examples individually:")
    print("  from example_usage import example_1_basic_query")
    print("  example_1_basic_query()")
    print("=" * 80)


if __name__ == "__main__":
    main()
