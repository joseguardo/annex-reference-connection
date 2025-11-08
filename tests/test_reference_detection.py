"""
Tests for the reference detection system.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from reference_detector import ReferenceDetector, Reference, ReferenceGraph


def test_clause_reference_detection():
    """Test detection of clause references."""
    print("\n" + "="*60)
    print("TEST: Clause Reference Detection")
    print("="*60)

    detector = ReferenceDetector()

    text = """
    Subject to clause 15.2 (Market Disruption), the Borrower may
    request a loan in accordance with clause 5.1 (Initial Conditions).
    """

    references = detector.detect_all_references(text)

    clause_refs = [ref for ref in references if ref.ref_type == "clause_reference"]

    print(f"\nText: {text}")
    print(f"\nDetected {len(clause_refs)} clause references:")

    for ref in clause_refs:
        print(f"  • Clause {ref.target}: {ref.title or 'N/A'}")
        print(f"    Relationship: {ref.relationship}")

    assert len(clause_refs) >= 2, f"Expected at least 2 clause references, found {len(clause_refs)}"
    print("\n✓ Test passed!")


def test_schedule_reference_detection():
    """Test detection of schedule references."""
    print("\n" + "="*60)
    print("TEST: Schedule Reference Detection")
    print("="*60)

    detector = ReferenceDetector()

    text = """
    The Conditions Precedent are set out in schedule 2 (Conditions Precedent)
    and the form is provided in schedule 5 (Form of Assignment Agreement).
    """

    references = detector.detect_all_references(text)

    schedule_refs = [ref for ref in references if ref.ref_type == "schedule_reference"]

    print(f"\nText: {text}")
    print(f"\nDetected {len(schedule_refs)} schedule references:")

    for ref in schedule_refs:
        print(f"  • Schedule {ref.target}: {ref.title or 'N/A'}")

    assert len(schedule_refs) >= 2, f"Expected at least 2 schedule references, found {len(schedule_refs)}"
    print("\n✓ Test passed!")


def test_definition_reference_detection():
    """Test detection of definition references."""
    print("\n" + "="*60)
    print("TEST: Definition Reference Detection")
    print("="*60)

    detector = ReferenceDetector()

    text = """
    "Acceptable Bank" means a bank whose long-term unsecured debt is rated
    at least A by Standard & Poor's. The "Facility Agent" shall maintain records.
    """

    references = detector.detect_all_references(text)

    definition_refs = [ref for ref in references if ref.ref_type == "definition_reference"]

    print(f"\nText: {text}")
    print(f"\nDetected {len(definition_refs)} definition references:")

    for ref in definition_refs:
        print(f"  • Term: \"{ref.target}\"")

    assert len(definition_refs) >= 2, f"Expected at least 2 definitions, found {len(definition_refs)}"
    print("\n✓ Test passed!")


def test_conditional_reference_detection():
    """Test detection of conditional references."""
    print("\n" + "="*60)
    print("TEST: Conditional Reference Detection")
    print("="*60)

    detector = ReferenceDetector()

    text = """
    Subject to clause 15.2 (Market Disruption), and as defined in
    clause 1.1, the Borrower shall act in accordance with schedule 9.
    """

    references = detector.detect_all_references(text)

    print(f"\nText: {text}")
    print(f"\nDetected {len(references)} total references:")

    # Group by relationship type
    by_relationship = {}
    for ref in references:
        rel = ref.relationship
        if rel not in by_relationship:
            by_relationship[rel] = []
        by_relationship[rel].append(ref)

    for rel, refs in by_relationship.items():
        print(f"\n  Relationship '{rel}': {len(refs)} references")
        for ref in refs:
            print(f"    • {ref.ref_type}: {ref.target}")

    # Check we detected conditional relationships
    conditional_refs = [ref for ref in references if ref.relationship != "direct"]
    assert len(conditional_refs) > 0, "Expected to find conditional references"
    print("\n✓ Test passed!")


def test_reference_graph_construction():
    """Test building a reference graph."""
    print("\n" + "="*60)
    print("TEST: Reference Graph Construction")
    print("="*60)

    detector = ReferenceDetector()

    documents = {
        "doc1": "See clause 2 and schedule 3 for details.",
        "doc2": "The \"Borrower\" means the entity defined in clause 1.",
        "doc3": "Subject to clause 2, this applies.",
    }

    graph = detector.build_reference_graph(documents)

    print(f"\nBuilt reference graph from {len(documents)} documents")
    print(f"  • Total references: {sum(len(refs) for refs in graph.references.values())}")
    print(f"  • Documents with references: {len(graph.references)}")

    print("\nReferences by document:")
    for doc_id, refs in graph.references.items():
        print(f"  • {doc_id}: {len(refs)} references")
        for ref in refs[:3]:  # Show first 3
            print(f"    - {ref.ref_type}: {ref.target}")

    # Check reverse references
    print("\nReverse references:")
    for target_id, sources in graph.reverse_references.items():
        if sources:
            print(f"  • {target_id} is referenced by: {sources}")

    assert len(graph.references) > 0, "Expected to build a graph with references"
    print("\n✓ Test passed!")


def test_reference_graph_traversal():
    """Test traversing the reference graph."""
    print("\n" + "="*60)
    print("TEST: Reference Graph Traversal")
    print("="*60)

    detector = ReferenceDetector()

    documents = {
        "1_definitions": "This defines terms.",
        "2_facilities": "See clause 1 and schedule 2.",
        "schedule_2": "Refer to clause 1 for definitions.",
    }

    graph = detector.build_reference_graph(documents)

    # Update indices manually for testing
    graph.clause_index["1"] = "1_definitions"
    graph.clause_index["2"] = "2_facilities"
    graph.schedule_index["2"] = "schedule_2"

    # Get related documents
    related = graph.get_related_documents("2_facilities", max_depth=2)

    print(f"\nStarting from '2_facilities'")
    print(f"Found {len(related)} related documents: {related}")

    print("\n✓ Test passed!")


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*80)
    print("RUNNING ALL REFERENCE DETECTION TESTS")
    print("="*80)

    tests = [
        test_clause_reference_detection,
        test_schedule_reference_detection,
        test_definition_reference_detection,
        test_conditional_reference_detection,
        test_reference_graph_construction,
        test_reference_graph_traversal,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"\n✗ Test failed: {e}")
            failed += 1
        except Exception as e:
            print(f"\n✗ Test error: {e}")
            failed += 1

    print("\n" + "="*80)
    print(f"TEST RESULTS: {passed} passed, {failed} failed")
    print("="*80)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
