"""
Example Neo4j Cypher Queries for Legal Document Analysis

This script demonstrates powerful graph queries that would be difficult
or impossible with traditional file-based storage.
"""

import os
from neo4j import GraphDatabase
from dotenv import load_dotenv


class QueryExamples:
    """Example queries demonstrating graph capabilities"""

    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def run_query(self, title: str, query: str, description: str = ""):
        """Run a query and display results"""
        print(f"\n{'='*80}")
        print(f"Query: {title}")
        print(f"{'='*80}")
        if description:
            print(f"Description: {description}\n")

        print("Cypher Query:")
        print(f"{query}\n")

        with self.driver.session() as session:
            result = session.run(query)
            records = list(result)

            if not records:
                print("No results found.")
                return

            print(f"Results ({len(records)} rows):")
            print("-" * 80)

            for i, record in enumerate(records, 1):
                print(f"{i}. {dict(record)}")
                if i >= 10:  # Limit output
                    print(f"... and {len(records) - 10} more results")
                    break

    def run_all_examples(self):
        """Run all example queries"""

        # 1. Find all Events of Default
        self.run_query(
            "All Events of Default",
            """
            MATCH (e:EventOfDefault)
            RETURN e.event_id, e.title, e.remedy_period, e.threshold
            ORDER BY e.event_id
            """,
            "List all events that trigger a default in the agreement"
        )

        # 2. Find clauses that reference specific definitions
        self.run_query(
            "Clauses Referencing 'Financial Indebtedness'",
            """
            MATCH (c:Clause)-[:REFERENCES]->(d:Definition {term: 'Financial Indebtedness'})
            RETURN c.clause_id, c.title, c.section_name
            ORDER BY c.clause_id
            LIMIT 10
            """,
            "Find all clauses that depend on the 'Financial Indebtedness' definition"
        )

        # 3. Definition dependency chain
        self.run_query(
            "Definition Dependency Chains",
            """
            MATCH path = (d1:Definition)-[:REFERENCES*1..3]->(d2:Definition)
            WHERE d1.term = 'Available Commitment'
            RETURN d1.term as from_term, d2.term as to_term, length(path) as depth
            ORDER BY depth, to_term
            LIMIT 15
            """,
            "Show how 'Available Commitment' depends on other definitions (up to 3 levels)"
        )

        # 4. Cross-referencing clauses
        self.run_query(
            "Most Referenced Clauses",
            """
            MATCH (c:Clause)<-[r:REFERENCES]-(referencing)
            WITH c, count(r) as ref_count
            WHERE ref_count > 0
            RETURN c.clause_id, c.title, ref_count
            ORDER BY ref_count DESC
            LIMIT 10
            """,
            "Find clauses that are most frequently referenced by others"
        )

        # 5. Events with remedy periods
        self.run_query(
            "Events of Default with Cure Periods",
            """
            MATCH (e:EventOfDefault)
            WHERE e.remedy_period IS NOT NULL
            RETURN e.event_id, e.title, e.remedy_period + ' Business Days' as cure_period
            ORDER BY toInteger(e.remedy_period)
            """,
            "List defaults that can be cured within a specified time period"
        )

        # 6. Events with financial thresholds
        self.run_query(
            "Events with Financial Thresholds",
            """
            MATCH (e:EventOfDefault)
            WHERE e.threshold IS NOT NULL
            RETURN e.event_id, e.title, '£' + e.threshold as threshold
            ORDER BY e.event_id
            """,
            "Show events that only trigger above certain financial thresholds"
        )

        # 7. Section complexity analysis
        self.run_query(
            "Sections by Complexity (Clause Count)",
            """
            MATCH (s:Section)-[:CONTAINS]->(c:Clause)
            WITH s, count(c) as clause_count
            RETURN s.name, clause_count
            ORDER BY clause_count DESC
            LIMIT 10
            """,
            "Identify most complex sections by number of clauses"
        )

        # 8. Definition categories
        self.run_query(
            "Definitions by Category",
            """
            MATCH (d:Definition)
            WITH d.category as category, count(d) as count
            RETURN category, count
            ORDER BY count DESC
            """,
            "Group definitions by their semantic category"
        )

        # 9. Party types and relationships
        self.run_query(
            "Party Types in Agreement",
            """
            MATCH (p:Party)
            RETURN p.name, p.type, substring(p.description, 0, 100) as description_preview
            ORDER BY p.type, p.name
            """,
            "List all parties and their roles"
        )

        # 10. Facility types
        self.run_query(
            "Credit Facilities Available",
            """
            MATCH (f:Facility)
            RETURN f.name, f.type, substring(f.description, 0, 150) as description
            ORDER BY f.type, f.name
            """,
            "Show all credit facilities in the agreement"
        )

        # 11. Facility relationships
        self.run_query(
            "Facility Providers and Recipients",
            """
            MATCH path = (lender:Party)-[:PROVIDES]->(f:Facility)-[:AVAILABLE_TO]->(borrower:Party)
            RETURN lender.name as provider, f.name as facility, borrower.name as recipient
            LIMIT 10
            """,
            "Map the flow of credit from lenders through facilities to borrowers"
        )

        # 12. Clause triggers events
        self.run_query(
            "Clauses That Trigger Defaults",
            """
            MATCH (c:Clause)-[:TRIGGERS]->(e:EventOfDefault)
            RETURN c.clause_id, c.title, e.event_id, e.title as event_title
            ORDER BY c.clause_id
            LIMIT 10
            """,
            "Show which clauses directly trigger events of default"
        )

        # 13. Section relationships
        self.run_query(
            "Document Structure Overview",
            """
            MATCH (s:Section)
            OPTIONAL MATCH (s)-[:CONTAINS]->(c:Clause)
            OPTIONAL MATCH (s)-[:CONTAINS]->(d:Definition)
            WITH s, count(DISTINCT c) as clauses, count(DISTINCT d) as definitions
            RETURN s.number as section_num, s.name, clauses, definitions
            ORDER BY s.number
            LIMIT 15
            """,
            "High-level overview of document structure"
        )

        # 14. Financial definitions
        self.run_query(
            "Financial & Covenant Definitions",
            """
            MATCH (d:Definition)
            WHERE d.category IN ['Financial', 'Covenant']
            RETURN d.term, d.category, substring(d.definition_text, 0, 100) as definition_preview
            ORDER BY d.category, d.term
            LIMIT 15
            """,
            "Focus on financial and covenant-related terms"
        )

        # 15. Shortest path between concepts
        self.run_query(
            "Connection Between 'Borrower' and 'Event of Default'",
            """
            MATCH path = shortestPath(
                (p:Party {name: 'Borrower'})-[*..5]-(e:EventOfDefault)
            )
            WITH path, length(path) as path_length
            ORDER BY path_length
            LIMIT 1
            RETURN
                [n in nodes(path) | labels(n)[0] + ': ' +
                 COALESCE(n.name, n.term, n.title, n.event_id)] as connection_chain,
                path_length
            """,
            "Find shortest relationship path between Borrower and any Event of Default"
        )

        # 16. Advanced: Risk surface analysis
        self.run_query(
            "Risk Surface: Events Linked to Multiple Clauses",
            """
            MATCH (e:EventOfDefault)<-[:TRIGGERS]-(c:Clause)
            WITH e, count(c) as trigger_count, collect(c.clause_id) as triggering_clauses
            WHERE trigger_count >= 1
            RETURN e.event_id, e.title, trigger_count, triggering_clauses[0..5] as sample_triggers
            ORDER BY trigger_count DESC
            LIMIT 10
            """,
            "Identify high-risk events with multiple triggering conditions"
        )

        print("\n" + "="*80)
        print("All example queries completed!")
        print("="*80)


def main():
    """Run all example queries"""
    load_dotenv()

    uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    user = os.getenv('NEO4J_USER', 'neo4j')
    password = os.getenv('NEO4J_PASSWORD', 'password')

    if password in ['password', 'your_password_here']:
        print("ERROR: Please configure Neo4j credentials in .env file")
        print("Copy .env.example to .env and update with your Neo4j password")
        return

    print("Neo4j Legal Document Analysis - Example Queries")
    print("="*80)

    queries = QueryExamples(uri, user, password)

    try:
        queries.run_all_examples()
    finally:
        queries.close()

    print("\n💡 Try these queries in Neo4j Browser (http://localhost:7474):")
    print("   - Visualize the full graph: MATCH (n) RETURN n LIMIT 100")
    print("   - Explore from a specific node: MATCH path = (d:Definition {term: 'Borrower'})-[*1..2]-(n) RETURN path")
    print("   - Custom filters: MATCH (e:EventOfDefault) WHERE e.remedy_period IS NOT NULL RETURN e")


if __name__ == "__main__":
    main()
