"""
Reference Detection Engine for Annex-Reference Linking.

This module provides functionality to detect and extract references between
documents and annexes, including clause references, schedule references,
and definition references.
"""

import re
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict

from config import (
    ReferencePatterns,
    REFERENCE_TYPES,
    REFERENCE_PRIORITY,
)


@dataclass
class Reference:
    """Represents a single reference found in a document."""

    # Type of reference (clause, schedule, definition, etc.)
    ref_type: str

    # The reference target (e.g., "15.2", "2", "Acceptable Bank")
    target: str

    # Optional title/description of the reference
    title: Optional[str] = None

    # Position in the source text (character offset)
    position: int = 0

    # Context around the reference (surrounding text)
    context: str = ""

    # Full matched text
    matched_text: str = ""

    # Priority score for this reference type
    priority: float = 0.5

    # Reference relationship type (subject_to, as_defined_in, in_accordance_with)
    relationship: str = "direct"

    def __post_init__(self):
        """Calculate priority based on reference type."""
        self.priority = REFERENCE_PRIORITY.get(self.ref_type, 0.5)

    def to_dict(self) -> Dict:
        """Convert reference to dictionary."""
        return {
            "ref_type": self.ref_type,
            "target": self.target,
            "title": self.title,
            "position": self.position,
            "context": self.context,
            "matched_text": self.matched_text,
            "priority": self.priority,
            "relationship": self.relationship,
        }

    def get_reference_id(self) -> str:
        """Generate a unique reference ID."""
        return f"{self.ref_type}:{self.target}"


@dataclass
class ReferenceGraph:
    """Represents the complete reference graph for a document."""

    # Mapping from source to list of references
    references: Dict[str, List[Reference]] = field(default_factory=dict)

    # Reverse mapping: target -> sources that reference it
    reverse_references: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))

    # Definition index: term -> definition location
    definition_index: Dict[str, str] = field(default_factory=dict)

    # Schedule index: schedule number -> file path
    schedule_index: Dict[str, str] = field(default_factory=dict)

    # Clause index: clause number -> file path
    clause_index: Dict[str, str] = field(default_factory=dict)

    def add_reference(self, source_id: str, reference: Reference):
        """Add a reference to the graph."""
        if source_id not in self.references:
            self.references[source_id] = []

        self.references[source_id].append(reference)

        # Add to reverse index
        target_id = reference.get_reference_id()
        self.reverse_references[target_id].add(source_id)

    def get_references_from(self, source_id: str) -> List[Reference]:
        """Get all references originating from a source."""
        return self.references.get(source_id, [])

    def get_references_to(self, target_id: str) -> Set[str]:
        """Get all sources that reference a target."""
        return self.reverse_references.get(target_id, set())

    def get_related_documents(
        self,
        document_id: str,
        max_depth: int = 2
    ) -> Set[str]:
        """
        Get all documents related to a given document through references.

        Args:
            document_id: The source document ID
            max_depth: Maximum depth for traversal

        Returns:
            Set of related document IDs
        """
        related = set()
        visited = set()
        queue = [(document_id, 0)]

        while queue:
            current_id, depth = queue.pop(0)

            if current_id in visited or depth > max_depth:
                continue

            visited.add(current_id)

            # Add documents this one references
            for ref in self.get_references_from(current_id):
                target_doc = self._reference_to_document_id(ref)
                if target_doc and target_doc not in visited:
                    related.add(target_doc)
                    if depth < max_depth:
                        queue.append((target_doc, depth + 1))

            # Add documents that reference this one
            for ref_type in REFERENCE_TYPES.values():
                target_id = f"{ref_type}:{current_id}"
                for source in self.get_references_to(target_id):
                    if source not in visited:
                        related.add(source)
                        if depth < max_depth:
                            queue.append((source, depth + 1))

        return related

    def _reference_to_document_id(self, reference: Reference) -> Optional[str]:
        """Convert a reference to a document ID."""
        if reference.ref_type == "schedule_reference":
            return self.schedule_index.get(reference.target)
        elif reference.ref_type == "clause_reference":
            # Extract main clause number (e.g., "15.2" -> "15")
            main_clause = reference.target.split('.')[0]
            return self.clause_index.get(main_clause)
        elif reference.ref_type == "definition_reference":
            return self.definition_index.get(reference.target)
        return None

    def to_dict(self) -> Dict:
        """Convert reference graph to dictionary."""
        return {
            "references": {
                source: [ref.to_dict() for ref in refs]
                for source, refs in self.references.items()
            },
            "reverse_references": {
                target: list(sources)
                for target, sources in self.reverse_references.items()
            },
            "definition_index": self.definition_index,
            "schedule_index": self.schedule_index,
            "clause_index": self.clause_index,
        }


class ReferenceDetector:
    """Detects and extracts references from document text."""

    def __init__(self, patterns: ReferencePatterns = None):
        """
        Initialize the reference detector.

        Args:
            patterns: Reference patterns to use for detection
        """
        self.patterns = patterns or ReferencePatterns()
        self.reference_graph = ReferenceGraph()

    def detect_all_references(
        self,
        text: str,
        context_window: int = 100
    ) -> List[Reference]:
        """
        Detect all references in a text.

        Args:
            text: The text to analyze
            context_window: Number of characters to include as context

        Returns:
            List of detected references
        """
        references = []

        # Detect clause references
        references.extend(self._detect_clause_references(text, context_window))

        # Detect schedule references
        references.extend(self._detect_schedule_references(text, context_window))

        # Detect part references
        references.extend(self._detect_part_references(text, context_window))

        # Detect definition references
        references.extend(self._detect_definition_references(text, context_window))

        # Detect section references
        references.extend(self._detect_section_references(text, context_window))

        # Detect conditional references (subject to, as defined in, etc.)
        references.extend(self._detect_conditional_references(text, context_window))

        # Sort by position
        references.sort(key=lambda r: r.position)

        return references

    def _detect_clause_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect clause references in text."""
        references = []

        for match in self.patterns.CLAUSE_PATTERN.finditer(text):
            clause_number = match.group(1)
            clause_title = match.group(2) if match.lastindex >= 2 else None

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type="clause_reference",
                target=clause_number,
                title=clause_title,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
            )
            references.append(ref)

        return references

    def _detect_schedule_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect schedule references in text."""
        references = []

        for match in self.patterns.SCHEDULE_PATTERN.finditer(text):
            schedule_number = match.group(1)
            schedule_title = match.group(2) if match.lastindex >= 2 else None

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type="schedule_reference",
                target=schedule_number,
                title=schedule_title,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
            )
            references.append(ref)

        return references

    def _detect_part_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect part references in text."""
        references = []

        for match in self.patterns.PART_PATTERN.finditer(text):
            part_number = match.group(1)
            part_title = match.group(2) if match.lastindex >= 2 else None

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type="part_reference",
                target=part_number,
                title=part_title,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
            )
            references.append(ref)

        return references

    def _detect_definition_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect definition references (terms in quotes)."""
        references = []

        for match in self.patterns.DEFINITION_PATTERN.finditer(text):
            term = match.group(1)

            # Filter out common phrases that aren't definitions
            if self._is_likely_definition(term, text, match.start()):
                context = self._extract_context(text, match.start(), context_window)

                ref = Reference(
                    ref_type="definition_reference",
                    target=term,
                    position=match.start(),
                    context=context,
                    matched_text=match.group(0),
                )
                references.append(ref)

        return references

    def _detect_section_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect section references in text."""
        references = []

        for match in self.patterns.SECTION_PATTERN.finditer(text):
            section_number = match.group(1)

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type="section_reference",
                target=section_number,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
            )
            references.append(ref)

        return references

    def _detect_conditional_references(
        self,
        text: str,
        context_window: int
    ) -> List[Reference]:
        """Detect conditional/procedural references (subject to, as defined in, etc.)."""
        references = []

        # "Subject to..." pattern
        for match in self.patterns.SUBJECT_TO_PATTERN.finditer(text):
            ref_type_str = match.group(1).lower()
            target = match.group(2)
            title = match.group(3) if match.lastindex >= 3 else None

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type=f"{ref_type_str}_reference",
                target=target,
                title=title,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
                relationship="subject_to",
            )
            references.append(ref)

        # "As defined in..." pattern
        for match in self.patterns.AS_DEFINED_PATTERN.finditer(text):
            ref_type_str = match.group(1).lower()
            target = match.group(2)

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type=f"{ref_type_str}_reference",
                target=target,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
                relationship="as_defined_in",
            )
            references.append(ref)

        # "In accordance with..." pattern
        for match in self.patterns.IN_ACCORDANCE_PATTERN.finditer(text):
            ref_type_str = match.group(1).lower()
            target = match.group(2)
            title = match.group(3) if match.lastindex >= 3 else None

            context = self._extract_context(text, match.start(), context_window)

            ref = Reference(
                ref_type=f"{ref_type_str}_reference",
                target=target,
                title=title,
                position=match.start(),
                context=context,
                matched_text=match.group(0),
                relationship="in_accordance_with",
            )
            references.append(ref)

        return references

    def _extract_context(
        self,
        text: str,
        position: int,
        window: int
    ) -> str:
        """Extract context around a reference position."""
        start = max(0, position - window)
        end = min(len(text), position + window)
        return text[start:end].strip()

    def _is_likely_definition(
        self,
        term: str,
        text: str,
        position: int
    ) -> bool:
        """
        Heuristic to determine if a quoted term is likely a definition.

        Args:
            term: The term in quotes
            text: Full text
            position: Position of the term in text

        Returns:
            True if likely a definition reference
        """
        # Check if near definition keywords
        context_start = max(0, position - 50)
        context_end = min(len(text), position + len(term) + 100)
        context = text[context_start:context_end].lower()

        definition_keywords = [
            'means',
            'defined',
            'definition',
            'includes',
            'refers to',
            'has the meaning',
        ]

        # If near definition keywords, it's likely a definition
        for keyword in definition_keywords:
            if keyword in context:
                return True

        # If term is capitalized and reasonably short, likely a definition
        if term[0].isupper() and 3 <= len(term) <= 50:
            return True

        return False

    def build_reference_graph(
        self,
        documents: Dict[str, str]
    ) -> ReferenceGraph:
        """
        Build a complete reference graph from multiple documents.

        Args:
            documents: Dictionary mapping document IDs to content

        Returns:
            Complete reference graph
        """
        graph = ReferenceGraph()

        # First pass: detect all references
        for doc_id, content in documents.items():
            references = self.detect_all_references(content)

            for ref in references:
                graph.add_reference(doc_id, ref)

            # Update indices
            self._update_indices(doc_id, content, graph)

        return graph

    def _update_indices(
        self,
        doc_id: str,
        content: str,
        graph: ReferenceGraph
    ):
        """Update reference graph indices based on document content."""
        # Extract schedule number from filename
        if 'schedule_' in doc_id:
            # e.g., "schedule_2_conditions_precedent" -> "2"
            parts = doc_id.split('_')
            if len(parts) > 1 and parts[1].isdigit():
                graph.schedule_index[parts[1]] = doc_id

        # Extract clause number from filename
        # e.g., "5_conditions_of_utilisation" -> "5"
        if doc_id[0].isdigit() and '_' in doc_id:
            main_clause = doc_id.split('_')[0]
            if main_clause.isdigit():
                graph.clause_index[main_clause] = doc_id

        # Extract definitions (terms followed by "means")
        definition_pattern = re.compile(r'"([A-Z][^"]+)"\s+means', re.MULTILINE)
        for match in definition_pattern.finditer(content):
            term = match.group(1)
            graph.definition_index[term] = doc_id
