"""
Neo4j Database Loader

Loads parsed legal document data into Neo4j graph database.
"""

import os
from typing import Dict, List
from neo4j import GraphDatabase
from dotenv import load_dotenv
from graph_schema import create_constraints, create_indexes


class Neo4jLoader:
    """Load legal document data into Neo4j"""

    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        print(f"✓ Connected to Neo4j at {uri}")

    def close(self):
        """Close the database connection"""
        self.driver.close()

    def clear_database(self):
        """Clear all nodes and relationships (for testing)"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("✓ Database cleared")

    def setup_schema(self):
        """Create constraints and indexes"""
        with self.driver.session() as session:
            session.execute_write(create_constraints)
            session.execute_write(create_indexes)
            print("✓ Schema created (constraints and indexes)")

    def load_data(self, parsed_data: Dict):
        """Load all parsed data into Neo4j"""
        with self.driver.session() as session:
            # Load nodes
            self._load_sections(session, parsed_data['sections'])
            self._load_clauses(session, parsed_data['clauses'])
            self._load_definitions(session, parsed_data['definitions'])
            self._load_parties(session, parsed_data['parties'])
            self._load_facilities(session, parsed_data['facilities'])
            self._load_events_of_default(session, parsed_data['events_of_default'])

            # Load relationships
            self._create_section_relationships(session, parsed_data)
            self._create_cross_references(session, parsed_data['references'])
            self._create_party_relationships(session)
            self._create_event_relationships(session)

        print("\n✓ All data loaded successfully!")

    def _load_sections(self, session, sections: List[Dict]):
        """Load Section nodes"""
        query = """
        UNWIND $sections AS section
        MERGE (s:Section {name: section.name})
        SET s.number = section.number,
            s.title = section.title,
            s.file_path = section.file_path,
            s.line_count = section.line_count
        """
        session.run(query, sections=sections)
        print(f"✓ Loaded {len(sections)} sections")

    def _load_clauses(self, session, clauses: List[Dict]):
        """Load Clause nodes"""
        query = """
        UNWIND $clauses AS clause
        MERGE (c:Clause {clause_id: clause.clause_id})
        SET c.title = clause.title,
            c.content = clause.content,
            c.section_name = clause.section_name,
            c.file_path = clause.file_path,
            c.line_number = clause.line_number
        """
        session.run(query, clauses=clauses)
        print(f"✓ Loaded {len(clauses)} clauses")

    def _load_definitions(self, session, definitions: List[Dict]):
        """Load Definition nodes"""
        query = """
        UNWIND $definitions AS def
        MERGE (d:Definition {term: def.term})
        SET d.definition_text = def.definition_text,
            d.file_path = def.file_path,
            d.line_number = def.line_number,
            d.category = def.category
        """
        session.run(query, definitions=definitions)
        print(f"✓ Loaded {len(definitions)} definitions")

    def _load_parties(self, session, parties: List[Dict]):
        """Load Party nodes"""
        query = """
        UNWIND $parties AS party
        MERGE (p:Party {name: party.name})
        SET p.type = party.type,
            p.description = party.description
        """
        session.run(query, parties=parties)
        print(f"✓ Loaded {len(parties)} parties")

    def _load_facilities(self, session, facilities: List[Dict]):
        """Load Facility nodes"""
        query = """
        UNWIND $facilities AS facility
        MERGE (f:Facility {name: facility.name})
        SET f.type = facility.type,
            f.description = facility.description,
            f.amount = facility.amount
        """
        session.run(query, facilities=facilities)
        print(f"✓ Loaded {len(facilities)} facilities")

    def _load_events_of_default(self, session, events: List[Dict]):
        """Load EventOfDefault nodes"""
        query = """
        UNWIND $events AS event
        MERGE (e:EventOfDefault {event_id: event.event_id})
        SET e.title = event.title,
            e.description = event.description,
            e.remedy_period = event.remedy_period,
            e.threshold = event.threshold
        """
        session.run(query, events=events)
        print(f"✓ Loaded {len(events)} events of default")

    def _create_section_relationships(self, session, parsed_data: Dict):
        """Create CONTAINS relationships between sections and their content"""
        # Section -> Clauses
        clause_query = """
        MATCH (s:Section), (c:Clause)
        WHERE c.section_name = s.name
        MERGE (s)-[:CONTAINS]->(c)
        """
        result = session.run(clause_query)
        print(f"✓ Created Section->Clause relationships")

        # Section -> Definitions (for definitions section)
        def_query = """
        MATCH (s:Section), (d:Definition)
        WHERE s.name CONTAINS 'DEFINITIONS'
        MERGE (s)-[:CONTAINS]->(d)
        """
        result = session.run(def_query)
        print(f"✓ Created Section->Definition relationships")

    def _create_cross_references(self, session, references: List[Dict]):
        """Create REFERENCES relationships"""
        # Clause -> Clause references
        clause_refs = [r for r in references if r['type'] == 'REFERENCES_CLAUSE']
        if clause_refs:
            query = """
            UNWIND $refs AS ref
            MATCH (c1:Clause {clause_id: ref.from_clause})
            MATCH (c2:Clause {clause_id: ref.to_clause})
            MERGE (c1)-[:REFERENCES]->(c2)
            """
            session.run(query, refs=clause_refs)
            print(f"✓ Created {len(clause_refs)} clause reference relationships")

        # Clause -> Definition references
        def_refs = [r for r in references if r['type'] == 'REFERENCES_DEFINITION']
        if def_refs:
            query = """
            UNWIND $refs AS ref
            MATCH (c:Clause {clause_id: ref.from_clause})
            MATCH (d:Definition {term: ref.to_definition})
            MERGE (c)-[:REFERENCES]->(d)
            """
            session.run(query, refs=def_refs)
            print(f"✓ Created {len(def_refs)} clause->definition reference relationships")

    def _create_party_relationships(self, session):
        """Create relationships between parties and facilities"""
        # Lenders PROVIDE facilities
        query1 = """
        MATCH (p:Party), (f:Facility)
        WHERE p.type = 'Lender'
        MERGE (p)-[:PROVIDES]->(f)
        """
        session.run(query1)

        # Borrowers receive facilities
        query2 = """
        MATCH (f:Facility), (p:Party)
        WHERE p.type = 'Borrower'
        MERGE (f)-[:AVAILABLE_TO]->(p)
        """
        session.run(query2)

        print(f"✓ Created party-facility relationships")

    def _create_event_relationships(self, session):
        """Create relationships for Events of Default"""
        # Find clauses that trigger events
        query = """
        MATCH (e:EventOfDefault), (c:Clause)
        WHERE c.clause_id = e.event_id
        MERGE (c)-[:TRIGGERS]->(e)
        """
        session.run(query)

        # Link events to referenced clauses (e.g., "clause 27.1")
        query2 = """
        MATCH (e:EventOfDefault)
        MATCH (c:Clause)
        WHERE e.description CONTAINS c.clause_id
          AND c.clause_id <> e.event_id
        MERGE (e)-[:REFERENCES]->(c)
        """
        session.run(query2)

        print(f"✓ Created event of default relationships")

    def get_statistics(self) -> Dict:
        """Get database statistics"""
        with self.driver.session() as session:
            stats = {}

            # Node counts
            node_types = ['Section', 'Clause', 'Definition', 'Party', 'Facility', 'EventOfDefault']
            for node_type in node_types:
                result = session.run(f"MATCH (n:{node_type}) RETURN count(n) as count")
                stats[node_type] = result.single()['count']

            # Relationship count
            result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            stats['Total Relationships'] = result.single()['count']

            return stats


def main():
    """Main execution function"""
    # Load environment variables
    load_dotenv()

    uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    user = os.getenv('NEO4J_USER', 'neo4j')
    password = os.getenv('NEO4J_PASSWORD', 'password')

    if password == 'password' or password == 'your_password_here':
        print("⚠ WARNING: Using default password. Please set NEO4J_PASSWORD in .env file")
        print("⚠ This script requires a running Neo4j instance")
        print("\nTo get started:")
        print("1. Install Neo4j Desktop or use Docker:")
        print("   docker run -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/your_password neo4j:latest")
        print("2. Copy .env.example to .env and set your password")
        print("3. Run this script again")
        return

    # Initialize loader
    loader = Neo4jLoader(uri, user, password)

    try:
        # Parse markdown files
        from markdown_parser import LegalDocumentParser

        base_path = "../Senior Facilities Agreement [Execution version](212684405_1) (1)_llamaparse"
        parser = LegalDocumentParser(base_path)

        print("\n=== Parsing Markdown Files ===")
        parser.parse_all_files()

        parsed_data = parser.get_parsed_data()

        # Load into Neo4j
        print("\n=== Setting Up Neo4j Schema ===")
        loader.clear_database()
        loader.setup_schema()

        print("\n=== Loading Data into Neo4j ===")
        loader.load_data(parsed_data)

        # Show statistics
        print("\n=== Database Statistics ===")
        stats = loader.get_statistics()
        for key, value in stats.items():
            print(f"{key}: {value}")

        print("\n✅ POC Complete! Visit http://localhost:7474 to explore the graph")

    finally:
        loader.close()


if __name__ == "__main__":
    main()
