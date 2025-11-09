"""
Markdown Parser for Legal Documents

Extracts structured entities from markdown files of legal agreements.
"""

import re
import os
from pathlib import Path
from typing import Dict, List, Tuple


class LegalDocumentParser:
    """Parse legal markdown documents into structured entities"""

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.sections = []
        self.clauses = []
        self.definitions = []
        self.parties = []
        self.facilities = []
        self.covenants = []
        self.events_of_default = []
        self.references = []

    def parse_all_files(self):
        """Parse all markdown files in the directory"""
        md_files = sorted(self.base_path.glob("*.md"))

        for md_file in md_files:
            print(f"Parsing {md_file.name}...")
            self.parse_file(md_file)

        # Extract additional entities
        self.extract_parties()
        self.extract_facilities()
        self.extract_cross_references()

        print(f"\n✓ Parsed {len(md_files)} files")
        print(f"✓ Found {len(self.sections)} sections")
        print(f"✓ Found {len(self.clauses)} clauses")
        print(f"✓ Found {len(self.definitions)} definitions")
        print(f"✓ Found {len(self.parties)} parties")
        print(f"✓ Found {len(self.facilities)} facilities")
        print(f"✓ Found {len(self.events_of_default)} events of default")

    def parse_file(self, file_path: Path):
        """Parse a single markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')

        # Extract section name from first H1
        section_match = re.search(r'^#\s+(.+?)$', content, re.MULTILINE)
        if section_match:
            section_name = section_match.group(1).strip()
            # Extract section number if present
            num_match = re.match(r'(\d+)\.\s+(.+)', section_name)
            if num_match:
                section_number = num_match.group(1)
                section_title = num_match.group(2)
            else:
                section_number = None
                section_title = section_name

            self.sections.append({
                'name': section_name,
                'number': section_number,
                'title': section_title,
                'file_path': str(file_path.relative_to(self.base_path.parent)),
                'line_count': len(lines)
            })

            # Parse based on section type
            if 'DEFINITIONS' in section_name.upper():
                self.parse_definitions(content, file_path, section_name)
            elif 'EVENTS OF DEFAULT' in section_name.upper():
                self.parse_events_of_default(content, file_path, section_name)
            elif 'FACILITIES' in section_name.upper():
                self.parse_facilities_section(content, file_path, section_name)
            else:
                self.parse_general_clauses(content, file_path, section_name)

    def parse_definitions(self, content: str, file_path: Path, section_name: str):
        """Extract term definitions from the definitions section"""
        # Pattern: "Term" means ... (ends at next definition or double newline)
        pattern = r'"([^"]+)"\s+means[:\s]+((?:.+?\n)*?)(?=\n\n|"[^"]+"\s+means|$)'

        for match in re.finditer(pattern, content, re.MULTILINE | re.DOTALL):
            term = match.group(1).strip()
            definition = match.group(2).strip()

            # Get line number
            line_number = content[:match.start()].count('\n') + 1

            # Categorize definition
            category = self.categorize_definition(term)

            self.definitions.append({
                'term': term,
                'definition_text': definition[:500],  # Truncate for storage
                'file_path': str(file_path.relative_to(self.base_path.parent)),
                'line_number': line_number,
                'section_name': section_name,
                'category': category
            })

    def categorize_definition(self, term: str) -> str:
        """Categorize a definition term"""
        term_lower = term.lower()

        if any(word in term_lower for word in ['lender', 'borrower', 'guarantor', 'obligor', 'agent']):
            return 'Party'
        elif any(word in term_lower for word in ['facility', 'loan', 'commitment']):
            return 'Facility'
        elif any(word in term_lower for word in ['covenant', 'undertaking']):
            return 'Covenant'
        elif any(word in term_lower for word in ['date', 'period', 'day']):
            return 'Temporal'
        elif any(word in term_lower for word in ['financial', 'ebitda', 'leverage', 'ratio']):
            return 'Financial'
        else:
            return 'General'

    def parse_events_of_default(self, content: str, file_path: Path, section_name: str):
        """Extract Events of Default"""
        # Pattern for subsections like "27.1 Non-Payment"
        clause_pattern = r'#\s+([\d.]+)\s+(.+?)$'

        clauses = list(re.finditer(clause_pattern, content, re.MULTILINE))

        for i, match in enumerate(clauses):
            clause_id = match.group(1).strip()
            title = match.group(2).strip()
            line_number = content[:match.start()].count('\n') + 1

            # Extract content until next clause or end
            start_pos = match.end()
            end_pos = clauses[i + 1].start() if i + 1 < len(clauses) else len(content)
            clause_content = content[start_pos:end_pos].strip()

            self.clauses.append({
                'clause_id': clause_id,
                'title': title,
                'content': clause_content[:1000],  # Truncate
                'section_name': section_name,
                'file_path': str(file_path.relative_to(self.base_path.parent)),
                'line_number': line_number
            })

            # Create Event of Default node
            # Extract remedy period if present
            remedy_match = re.search(r'(\d+)\s+Business Days?', clause_content)
            remedy_period = remedy_match.group(1) if remedy_match else None

            # Extract threshold if present
            threshold_match = re.search(r'£([\d,]+)', clause_content)
            threshold = threshold_match.group(1) if threshold_match else None

            self.events_of_default.append({
                'event_id': clause_id,
                'title': title,
                'description': clause_content[:500],
                'remedy_period': remedy_period,
                'threshold': threshold,
                'section_name': section_name
            })

    def parse_facilities_section(self, content: str, file_path: Path, section_name: str):
        """Parse facilities section to extract facility information"""
        self.parse_general_clauses(content, file_path, section_name)

    def parse_general_clauses(self, content: str, file_path: Path, section_name: str):
        """Extract general clauses from any section"""
        clause_pattern = r'#\s+([\d.]+)\s+(.+?)$'

        clauses = list(re.finditer(clause_pattern, content, re.MULTILINE))

        for i, match in enumerate(clauses):
            clause_id = match.group(1).strip()
            title = match.group(2).strip()
            line_number = content[:match.start()].count('\n') + 1

            start_pos = match.end()
            end_pos = clauses[i + 1].start() if i + 1 < len(clauses) else len(content)
            clause_content = content[start_pos:end_pos].strip()

            self.clauses.append({
                'clause_id': clause_id,
                'title': title,
                'content': clause_content[:1000],
                'section_name': section_name,
                'file_path': str(file_path.relative_to(self.base_path.parent)),
                'line_number': line_number
            })

    def extract_parties(self):
        """Extract party entities from definitions"""
        party_terms = ['Borrower', 'Lender', 'Guarantor', 'Obligor', 'Facility Agent',
                      'Security Agent', 'Parent', 'Company', 'Original Lender',
                      'Ancillary Lender', 'Increase Lender']

        for definition in self.definitions:
            if definition['term'] in party_terms:
                self.parties.append({
                    'name': definition['term'],
                    'type': self.get_party_type(definition['term']),
                    'description': definition['definition_text'][:200]
                })

    def get_party_type(self, term: str) -> str:
        """Determine party type"""
        if 'Borrower' in term:
            return 'Borrower'
        elif 'Lender' in term:
            return 'Lender'
        elif 'Guarantor' in term:
            return 'Guarantor'
        elif 'Agent' in term:
            return 'Agent'
        else:
            return 'Other'

    def extract_facilities(self):
        """Extract facility entities from definitions"""
        facility_terms = ['Facility A', 'Revolving Facility', 'CAR Facility',
                         'Ancillary Facility', 'Term Facility']

        for definition in self.definitions:
            if any(fac in definition['term'] for fac in facility_terms):
                self.facilities.append({
                    'name': definition['term'],
                    'type': self.get_facility_type(definition['term']),
                    'description': definition['definition_text'][:200],
                    'amount': None  # Would need more parsing to extract
                })

    def get_facility_type(self, term: str) -> str:
        """Determine facility type"""
        if 'Term' in term or 'Facility A' in term:
            return 'Term Loan'
        elif 'Revolving' in term:
            return 'Revolving Credit'
        elif 'CAR' in term:
            return 'CAR'
        elif 'Ancillary' in term:
            return 'Ancillary'
        else:
            return 'Other'

    def extract_cross_references(self):
        """Extract cross-references between clauses and definitions"""
        # Pattern for "clause X.Y" references
        clause_ref_pattern = r'\b[Cc]lause\s+([\d.]+)'

        for clause in self.clauses:
            # Find all clause references in this clause's content
            refs = re.findall(clause_ref_pattern, clause['content'])
            for ref in refs:
                if ref != clause['clause_id']:  # Don't self-reference
                    self.references.append({
                        'from_clause': clause['clause_id'],
                        'to_clause': ref,
                        'type': 'REFERENCES_CLAUSE'
                    })

            # Find definition references (terms in quotes)
            def_pattern = r'"([^"]+)"'
            def_refs = re.findall(def_pattern, clause['content'])
            for def_ref in def_refs[:10]:  # Limit to avoid noise
                if any(d['term'] == def_ref for d in self.definitions):
                    self.references.append({
                        'from_clause': clause['clause_id'],
                        'to_definition': def_ref,
                        'type': 'REFERENCES_DEFINITION'
                    })

    def get_parsed_data(self) -> Dict:
        """Return all parsed data"""
        return {
            'sections': self.sections,
            'clauses': self.clauses,
            'definitions': self.definitions,
            'parties': self.parties,
            'facilities': self.facilities,
            'covenants': self.covenants,
            'events_of_default': self.events_of_default,
            'references': self.references
        }
