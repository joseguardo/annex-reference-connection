"""
Neo4j Graph Schema for Senior Facilities Agreement

This module defines the graph structure for modeling legal documents.

Node Types:
- Section: Main document sections
- Clause: Individual clauses within sections
- Definition: Legal term definitions
- Party: Entities involved (Borrowers, Lenders, etc.)
- Facility: Credit facilities
- Covenant: Financial and operational covenants
- EventOfDefault: Default triggers

Relationship Types:
- CONTAINS: Section contains clauses/definitions
- REFERENCES: Cross-references between entities
- TRIGGERS: What causes what (e.g., covenant breach triggers default)
- BOUND_BY: Parties bound by covenants
- PROVIDES: Lenders provide facilities
- AVAILABLE_TO: Facilities available to borrowers
"""

SCHEMA = {
    "nodes": {
        "Section": {
            "properties": ["name", "number", "file_path", "line_count"],
            "constraints": ["name"]
        },
        "Clause": {
            "properties": ["clause_id", "title", "content", "section_name", "file_path", "line_number"],
            "constraints": ["clause_id"]
        },
        "Definition": {
            "properties": ["term", "definition_text", "file_path", "line_number", "category"],
            "constraints": ["term"]
        },
        "Party": {
            "properties": ["name", "type", "description"],
            "constraints": ["name"]
        },
        "Facility": {
            "properties": ["name", "type", "description", "amount"],
            "constraints": ["name"]
        },
        "Covenant": {
            "properties": ["name", "type", "description", "threshold"],
            "constraints": ["name"]
        },
        "EventOfDefault": {
            "properties": ["event_id", "title", "description", "remedy_period", "threshold"],
            "constraints": ["event_id"]
        }
    },

    "relationships": [
        ("Section", "CONTAINS", "Clause"),
        ("Section", "CONTAINS", "Definition"),
        ("Clause", "REFERENCES", "Definition"),
        ("Clause", "REFERENCES", "Clause"),
        ("Clause", "TRIGGERS", "EventOfDefault"),
        ("Definition", "REFERENCES", "Definition"),
        ("Party", "BOUND_BY", "Covenant"),
        ("Party", "PROVIDES", "Facility"),
        ("Facility", "AVAILABLE_TO", "Party"),
        ("Covenant", "TRIGGERS", "EventOfDefault"),
        ("EventOfDefault", "REFERENCES", "Clause"),
        ("EventOfDefault", "REFERENCES", "Covenant")
    ]
}

def create_constraints(tx):
    """Create uniqueness constraints for all node types"""
    constraints = [
        "CREATE CONSTRAINT section_name IF NOT EXISTS FOR (s:Section) REQUIRE s.name IS UNIQUE",
        "CREATE CONSTRAINT clause_id IF NOT EXISTS FOR (c:Clause) REQUIRE c.clause_id IS UNIQUE",
        "CREATE CONSTRAINT definition_term IF NOT EXISTS FOR (d:Definition) REQUIRE d.term IS UNIQUE",
        "CREATE CONSTRAINT party_name IF NOT EXISTS FOR (p:Party) REQUIRE p.name IS UNIQUE",
        "CREATE CONSTRAINT facility_name IF NOT EXISTS FOR (f:Facility) REQUIRE f.name IS UNIQUE",
        "CREATE CONSTRAINT covenant_name IF NOT EXISTS FOR (c:Covenant) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT event_id IF NOT EXISTS FOR (e:EventOfDefault) REQUIRE e.event_id IS UNIQUE"
    ]

    for constraint in constraints:
        tx.run(constraint)

def create_indexes(tx):
    """Create indexes for common search patterns"""
    indexes = [
        "CREATE INDEX section_number IF NOT EXISTS FOR (s:Section) ON (s.number)",
        "CREATE INDEX clause_section IF NOT EXISTS FOR (c:Clause) ON (c.section_name)",
        "CREATE INDEX definition_category IF NOT EXISTS FOR (d:Definition) ON (d.category)",
        "CREATE INDEX party_type IF NOT EXISTS FOR (p:Party) ON (p.type)",
        "CREATE INDEX facility_type IF NOT EXISTS FOR (f:Facility) ON (f.type)",
        "CREATE INDEX covenant_type IF NOT EXISTS FOR (c:Covenant) ON (c.type)"
    ]

    for index in indexes:
        tx.run(index)
