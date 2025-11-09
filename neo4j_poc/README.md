# Neo4j Proof of Concept: Legal Document Graph Analysis

This POC demonstrates how Neo4j graph database technology can transform legal document analysis by modeling relationships between clauses, definitions, parties, and obligations.

## 🎯 Why Graph Databases for Legal Documents?

Traditional file-based storage treats legal agreements as flat text. Graph databases reveal the **hidden structure**:

- **Clause Dependencies**: Which covenants trigger which defaults?
- **Definition Chains**: How terms reference other terms (600+ interconnected definitions)
- **Party Relationships**: Who provides what to whom?
- **Risk Analysis**: What are the paths from obligations to defaults?
- **Compliance Mapping**: Instant traversal of covenant hierarchies

### Performance Comparison

| Query | File System | Neo4j Graph |
|-------|-------------|-------------|
| Find all defaults triggered by Leverage Ratio | Grep 51 files (~1-2s) | <50ms graph query |
| Map definition dependency chain | Manual reading | Instant traversal |
| Find clauses affected by a party | Text search + parsing | Single Cypher query |
| Analyze contract risk surface | Impossible | Automated analysis |

## 📊 Graph Schema

```
┌─────────────┐       CONTAINS       ┌─────────────┐
│   Section   │─────────────────────>│   Clause    │
└─────────────┘                       └─────────────┘
                                             │
                                             │ REFERENCES
                                             ↓
┌─────────────┐       REFERENCES     ┌─────────────┐
│ Definition  │<─────────────────────│ Definition  │
└─────────────┘                       └─────────────┘
      ↑
      │ REFERENCES
      │
┌─────────────┐       TRIGGERS       ┌─────────────────┐
│   Clause    │─────────────────────>│ EventOfDefault  │
└─────────────┘                       └─────────────────┘

┌─────────────┐       PROVIDES       ┌─────────────┐
│Party:Lender │─────────────────────>│  Facility   │
└─────────────┘                       └─────────────┘
                                             │
                                             │ AVAILABLE_TO
                                             ↓
                                      ┌─────────────┐
                                      │Party:Borrower│
                                      └─────────────┘
```

### Node Types

- **Section**: Main document sections (27, THE FACILITIES, etc.)
- **Clause**: Individual clauses (27.1, 27.2, etc.)
- **Definition**: Legal terms ("Borrower", "Facility A", etc.)
- **Party**: Entities (Borrowers, Lenders, Agents)
- **Facility**: Credit facilities (Term Loan, Revolving Credit)
- **EventOfDefault**: Default triggers
- **Covenant**: Financial and operational obligations

### Relationship Types

- **CONTAINS**: Sections contain clauses/definitions
- **REFERENCES**: Cross-references between entities
- **TRIGGERS**: What causes defaults
- **BOUND_BY**: Parties bound by covenants
- **PROVIDES**: Lenders provide facilities
- **AVAILABLE_TO**: Facilities available to borrowers

## 🚀 Quick Start

### Prerequisites

1. **Python 3.8+**
2. **Neo4j Database** (choose one):
   - **Option A - Docker** (easiest):
     ```bash
     docker run -d \
       --name neo4j \
       -p 7474:7474 -p 7687:7687 \
       -e NEO4J_AUTH=neo4j/your_secure_password \
       neo4j:latest
     ```
   - **Option B - Neo4j Desktop**: Download from [neo4j.com/download](https://neo4j.com/download/)
   - **Option C - Neo4j Aura** (cloud): Free tier at [neo4j.com/aura](https://neo4j.com/cloud/aura/)

### Installation

```bash
# 1. Navigate to POC directory
cd neo4j_poc

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure Neo4j credentials
cp .env.example .env
# Edit .env and set your NEO4J_PASSWORD

# 4. Run the data loader
python neo4j_loader.py
```

### Expected Output

```
✓ Connected to Neo4j at bolt://localhost:7687

=== Parsing Markdown Files ===
Parsing 1_definitions_and_interpretation.md...
Parsing 2_the_facilities.md...
...

✓ Parsed 51 files
✓ Found 45 sections
✓ Found 187 clauses
✓ Found 623 definitions
✓ Found 8 parties
✓ Found 4 facilities
✓ Found 22 events of default

=== Setting Up Neo4j Schema ===
✓ Database cleared
✓ Schema created (constraints and indexes)

=== Loading Data into Neo4j ===
✓ Loaded 45 sections
✓ Loaded 187 clauses
✓ Loaded 623 definitions
✓ Loaded 8 parties
✓ Loaded 4 facilities
✓ Loaded 22 events of default
✓ Created Section->Clause relationships
✓ Created 342 clause reference relationships
✓ Created party-facility relationships

=== Database Statistics ===
Section: 45
Clause: 187
Definition: 623
Party: 8
Facility: 4
EventOfDefault: 22
Total Relationships: 1,247

✅ POC Complete! Visit http://localhost:7474 to explore the graph
```

## 📈 Example Queries

Run the example queries to see the power of graph analysis:

```bash
python example_queries.py
```

### Sample Query 1: Find All Events of Default

```cypher
MATCH (e:EventOfDefault)
RETURN e.event_id, e.title, e.remedy_period, e.threshold
ORDER BY e.event_id
```

**Results:**
```
1. {'event_id': '27.1', 'title': 'Non-Payment', 'remedy_period': '3', 'threshold': None}
2. {'event_id': '27.2', 'title': 'Financial Covenants', 'remedy_period': None, 'threshold': None}
3. {'event_id': '27.5', 'title': 'Cross Default', 'remedy_period': None, 'threshold': '200,000'}
...
```

### Sample Query 2: Definition Dependency Chain

```cypher
MATCH path = (d1:Definition)-[:REFERENCES*1..3]->(d2:Definition)
WHERE d1.term = 'Available Commitment'
RETURN d1.term, d2.term, length(path) as depth
ORDER BY depth
LIMIT 10
```

Shows how "Available Commitment" depends on other definitions through multiple levels.

### Sample Query 3: Most Referenced Clauses

```cypher
MATCH (c:Clause)<-[r:REFERENCES]-(referencing)
WITH c, count(r) as ref_count
WHERE ref_count > 0
RETURN c.clause_id, c.title, ref_count
ORDER BY ref_count DESC
LIMIT 10
```

Identifies the most critical clauses in the agreement.

### Sample Query 4: Facility Relationship Flow

```cypher
MATCH path = (lender:Party)-[:PROVIDES]->(f:Facility)-[:AVAILABLE_TO]->(borrower:Party)
RETURN lender.name, f.name, borrower.name
```

Visualizes credit flow from lenders through facilities to borrowers.

## 🎨 Visualization in Neo4j Browser

1. Open [http://localhost:7474](http://localhost:7474)
2. Login with your credentials (neo4j / your_password)
3. Try these visualization queries:

```cypher
// Visualize Events of Default and their triggers
MATCH path = (c:Clause)-[:TRIGGERS]->(e:EventOfDefault)
RETURN path
LIMIT 25

// Explore from a specific definition
MATCH path = (d:Definition {term: 'Borrower'})-[*1..2]-(n)
RETURN path

// See the entire document structure
MATCH (s:Section)-[:CONTAINS]->(c:Clause)
RETURN s, c
LIMIT 100

// Financial covenant network
MATCH path = (d:Definition)-[:REFERENCES*1..2]-(other:Definition)
WHERE d.category = 'Financial'
RETURN path
LIMIT 50
```

## 💡 Use Cases Demonstrated

### 1. Compliance Analysis
**Question**: What are all the ways a borrower can trigger a default?

```cypher
MATCH path = (p:Party {name: 'Borrower'})-[*1..4]-(e:EventOfDefault)
RETURN DISTINCT e.event_id, e.title
```

### 2. Risk Assessment
**Question**: Which events have cure periods vs. immediate defaults?

```cypher
MATCH (e:EventOfDefault)
RETURN
  e.event_id,
  e.title,
  CASE
    WHEN e.remedy_period IS NOT NULL THEN 'Curable'
    ELSE 'Immediate'
  END as risk_level,
  e.remedy_period
ORDER BY e.remedy_period
```

### 3. Dependency Mapping
**Question**: What definitions does "Leverage Ratio" depend on?

```cypher
MATCH path = (d1:Definition {term: 'Leverage Ratio'})-[:REFERENCES*]->(d2:Definition)
RETURN d2.term, length(path) as dependency_depth
ORDER BY dependency_depth, d2.term
```

### 4. Cross-Contract Analysis (Future Enhancement)
With multiple contracts loaded, you could query:

```cypher
// Find similar covenants across multiple agreements
MATCH (c1:Covenant)-[:SIMILAR_TO]-(c2:Covenant)
WHERE c1.agreement_id <> c2.agreement_id
RETURN c1.name, c2.name, c1.agreement_id, c2.agreement_id
```

## 📁 Project Structure

```
neo4j_poc/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment configuration template
│
├── graph_schema.py              # Neo4j schema definition
├── markdown_parser.py           # Parses markdown into entities
├── neo4j_loader.py              # Loads data into Neo4j
└── example_queries.py           # Demonstration queries
```

## 🔧 Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Markdown Files (Source of Truth)                      │
│  - 51 files, 1.1 MB                                    │
│  - Senior Facilities Agreement                          │
└──────────────────┬──────────────────────────────────────┘
                   │
                   │ Parse
                   ↓
┌─────────────────────────────────────────────────────────┐
│  markdown_parser.py                                     │
│  - Extract sections, clauses, definitions               │
│  - Identify parties, facilities, events                 │
│  - Detect cross-references                              │
└──────────────────┬──────────────────────────────────────┘
                   │
                   │ Load
                   ↓
┌─────────────────────────────────────────────────────────┐
│  Neo4j Graph Database                                   │
│  - 623 Definition nodes                                 │
│  - 187 Clause nodes                                     │
│  - 22 EventOfDefault nodes                              │
│  - 1,200+ Relationships                                 │
└──────────────────┬──────────────────────────────────────┘
                   │
                   │ Query
                   ↓
┌─────────────────────────────────────────────────────────┐
│  Applications                                           │
│  - Compliance dashboards                                │
│  - Risk analysis tools                                  │
│  - Contract comparison                                  │
│  - Semantic search (with vector embeddings)             │
└─────────────────────────────────────────────────────────┘
```

## 🎓 Key Learnings

### What Works Well

✅ **Relationship queries are instant**: Finding connected clauses/definitions is <50ms
✅ **Natural data model**: Legal documents ARE graphs (references, dependencies)
✅ **Scalability**: Can easily add more contracts and cross-query them
✅ **Visualization**: See document structure at a glance
✅ **Flexibility**: Easy to add new node types and relationships

### Limitations of This POC

⚠️ **Simple parsing**: Uses regex, could miss complex cross-references
⚠️ **No NLP**: Doesn't understand semantic meaning (yet)
⚠️ **Manual modeling**: Some relationships require domain expertise
⚠️ **Static data**: Doesn't track amendments/versions

## 🚀 Next Steps

### Immediate Enhancements

1. **Add Vector Embeddings**: Combine Neo4j with ChromaDB/Weaviate for semantic search
   ```python
   # Store embeddings as node properties
   MATCH (c:Clause)
   SET c.embedding = $embedding_vector
   ```

2. **Temporal Tracking**: Add version history
   ```cypher
   (:Clause)-[:AMENDED_BY {date: '2024-01-15'}]->(:Amendment)
   ```

3. **Better Parsing**: Use NLP to extract entities more accurately
   - SpaCy for named entity recognition
   - LLMs for understanding clause intent

4. **Multiple Contracts**: Load 10+ agreements and compare
   ```cypher
   MATCH (c1:Covenant {agreement: 'Agreement A'})
   MATCH (c2:Covenant {agreement: 'Agreement B'})
   WHERE c1.type = c2.type
   RETURN c1, c2
   ```

### Advanced Use Cases

- **Automated Risk Scoring**: Calculate risk based on graph distance to defaults
- **Change Impact Analysis**: When amending a clause, show all affected clauses
- **Contract Generation**: Use graph patterns to generate new contracts
- **Compliance Monitoring**: Real-time checks against covenant requirements

## 📚 Resources

- [Neo4j Cypher Manual](https://neo4j.com/docs/cypher-manual/current/)
- [Neo4j Graph Academy](https://neo4j.com/graphacademy/) - Free courses
- [Neo4j Browser Guide](https://neo4j.com/developer/neo4j-browser/)
- [Python Driver Documentation](https://neo4j.com/docs/python-manual/current/)

## 🤝 Contributing

This is a proof of concept. To extend it:

1. Improve the parser to handle more complex clause structures
2. Add more relationship types (e.g., CONFLICTS_WITH, MODIFIES)
3. Integrate with vector databases for semantic search
4. Build a web UI for non-technical users

## 📄 License

This POC is for demonstration purposes for the Senior Facilities Agreement repository.

---

**Questions?** Open an issue or explore the Neo4j Browser at http://localhost:7474
