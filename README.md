# Annex-Reference Linking RAG System

A Retrieval-Augmented Generation (RAG) system that automatically manages and retrieves documents with their associated annexes and references. When any part of a document is retrieved during a query, the system ensures that related content (annexes, schedules, definitions, cross-references) is also retrieved and presented together as a cohesive unit.

## 🎯 Key Features

### 1. **Automatic Reference Detection**
- Detects clause references (e.g., "clause 15.2 (Market Disruption)")
- Identifies schedule/annex references (e.g., "schedule 2 (Conditions Precedent)")
- Extracts definition references (e.g., "Acceptable Bank")
- Recognizes conditional references ("subject to", "as defined in", etc.)

### 2. **Intelligent Metadata Encoding**
- Each document chunk is enriched with:
  - Document ID and source location
  - Section/clause numbers
  - Schedule/annex indicators
  - List of references to other documents
  - List of documents that reference this chunk
  - Defined terms (if applicable)

### 3. **Reference Graph Construction**
- Builds a complete bidirectional reference graph
- Maps all relationships between documents and annexes
- Indexes definitions, schedules, and clauses
- Enables traversal to find related content

### 4. **Paired Content Retrieval**
- When a document is retrieved, automatically includes:
  - **Primary content**: Direct matches to the query
  - **Referenced annexes**: Schedules and documents cited in the primary content
  - **Referencing content**: Documents that cite the primary content
  - **Definitions**: Relevant term definitions
- All content presented as a unified, coherent response

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    DOCUMENT INGESTION                        │
│  1. Parse documents (Markdown/PDF)                          │
│  2. Detect references (patterns + regex)                    │
│  3. Build reference graph                                   │
│  4. Create chunks with metadata                             │
│  5. Generate embeddings                                     │
│  6. Store in vector database                                │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                    RETRIEVAL PIPELINE                        │
│  1. Query → Generate embedding                              │
│  2. Vector similarity search (top K chunks)                 │
│  3. Reference expansion:                                    │
│     - Find referenced documents (annexes/schedules)         │
│     - Find referencing documents                            │
│     - Retrieve relevant definitions                         │
│  4. Construct cohesive context                              │
│  5. Return complete result with all related content         │
└─────────────────────────────────────────────────────────────┘
```

## 📦 Installation

### 1. Clone the repository
```bash
git clone <repository-url>
cd annex-reference-connection
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up environment variables (if using OpenAI)
```bash
# Create .env file
echo "OPENAI_API_KEY=your-api-key-here" > .env
```

## 🚀 Quick Start

### Ingest Documents

```bash
# Using simple embeddings (for testing)
python src/main.py --mode ingest --embedding-provider simple

# Using OpenAI embeddings (recommended for production)
python src/main.py --mode ingest --embedding-provider openai

# Using HuggingFace embeddings (open-source)
python src/main.py --mode ingest --embedding-provider huggingface
```

### Query the System

```bash
# Basic query
python src/main.py --mode query --query "What are the conditions precedent?"

# Query with custom settings
python src/main.py --mode query \
    --query "What happens during market disruption?" \
    --top-k 5

# Query without reference expansion (to compare)
python src/main.py --mode query \
    --query "What are the financial covenants?" \
    --no-expansion
```

### View Statistics

```bash
python src/main.py --mode stats
```

## 💻 Programmatic Usage

### Example 1: Basic Query with Reference Expansion

```python
from src.main import AnnexReferenceRAGPipeline

# Initialize pipeline
pipeline = AnnexReferenceRAGPipeline()

# Ingest documents (one-time operation)
pipeline.ingest_corpus()

# Query with automatic reference expansion
result = pipeline.query(
    query="What are the conditions precedent for initial utilisation?",
    top_k=3,
    enable_expansion=True,
)

# Access results
print(f"Primary chunks: {len(result.primary_chunks)}")
print(f"Referenced annexes: {len(result.referenced_chunks)}")
print(f"Full context: {result.combined_context}")
```

### Example 2: Direct Reference Lookup

```python
from src.retrieval_engine import RetrievalEngine
from src.main import AnnexReferenceRAGPipeline

pipeline = AnnexReferenceRAGPipeline()
engine = RetrievalEngine(
    vector_store_manager=pipeline.vector_store_manager
)

# Look up a specific schedule
results = engine.retrieve_by_reference(
    ref_type="schedule",
    target="2"  # Schedule 2
)

for chunk, score in results:
    print(f"Content: {chunk.content}")
```

### Example 3: Analyze Document References

```python
# Get all references for a document
refs = engine.get_document_references("5_conditions_of_utilisation")

print(f"This document references: {refs['references_to']}")
print(f"Referenced by: {refs['referenced_by']}")
```

## 📊 System Components

### 1. **config.py**
Configuration for all system components:
- Reference detection patterns
- Chunking strategy
- Embedding settings
- Vector store configuration
- Retrieval parameters

### 2. **reference_detector.py**
Reference detection engine:
- Pattern matching for various reference types
- Reference extraction with context
- Reference graph construction
- Definition indexing

### 3. **document_processor.py**
Document processing and chunking:
- Markdown parsing
- Intelligent chunking (respects section boundaries)
- Metadata extraction
- Reference enrichment

### 4. **vector_store.py**
Vector database management:
- Embedding generation (OpenAI/HuggingFace/Simple)
- ChromaDB integration
- Metadata storage
- Efficient retrieval

### 5. **retrieval_engine.py**
Retrieval with reference expansion:
- Semantic search
- Reference graph traversal
- Automatic content pairing
- Context construction

### 6. **main.py**
Pipeline orchestration:
- End-to-end workflow
- CLI interface
- Configuration management

## 🎓 Key Concepts

### Reference Types

| Type | Example | Description |
|------|---------|-------------|
| **Clause Reference** | `clause 15.2 (Market Disruption)` | Reference to another clause |
| **Schedule Reference** | `schedule 2 (Conditions Precedent)` | Reference to an annex/schedule |
| **Definition Reference** | `"Acceptable Bank"` | Reference to a defined term |
| **Conditional Reference** | `subject to clause 15.2` | Conditional relationship |
| **Procedural Reference** | `in accordance with schedule 5` | Procedural relationship |

### Metadata Schema

Each chunk includes:
```json
{
  "chunk_id": "unique-identifier",
  "document_id": "5_conditions_of_utilisation",
  "section_number": "5",
  "section_title": "Conditions of Utilisation",
  "is_schedule": false,
  "schedule_number": null,
  "references_to": [
    {"ref_type": "clause_reference", "target": "2.1", "title": "The Facilities"},
    {"ref_type": "schedule_reference", "target": "2", "title": "Conditions Precedent"}
  ],
  "referenced_by": ["6_utilisation", "23_representations"],
  "defined_terms": [],
  "reference_count": 12
}
```

### Reference Graph

The reference graph is a bidirectional structure:
- **Forward references**: Document A references Document B
- **Reverse references**: Document B is referenced by Document A
- **Indices**: Fast lookup for schedules, clauses, and definitions

## 🔧 Configuration

### Chunking Configuration

```python
from src.config import ChunkingConfig

config = ChunkingConfig()
config.CHUNK_SIZE = 1024  # Token size
config.CHUNK_OVERLAP = 200  # Overlap between chunks
config.RESPECT_BOUNDARIES = True  # Respect section boundaries
```

### Embedding Configuration

```python
from src.config import EmbeddingConfig

config = EmbeddingConfig()
config.PROVIDER = "openai"  # or "huggingface" or "simple"
config.MODEL_NAME = "text-embedding-3-large"
config.BATCH_SIZE = 100
```

### Retrieval Configuration

```python
from src.config import RetrievalConfig

config = RetrievalConfig()
config.TOP_K = 5  # Initial retrieval count
config.ENABLE_REFERENCE_EXPANSION = True
config.MAX_EXPANSION_DEPTH = 2  # How deep to traverse references
config.INCLUDE_DEFINITIONS = True
```

## 🧪 Testing

Run the example usage:

```bash
python src/example_usage.py
```

This will demonstrate:
1. Complete pipeline (ingestion + retrieval)
2. Reference expansion
3. Definition lookup
4. Direct reference queries
5. Document analysis

## 📚 Use Cases

### Legal Documents
- Contract analysis with automatic schedule retrieval
- Clause interpretation with related definitions
- Cross-reference resolution

### Technical Documentation
- API documentation with automatic endpoint linking
- Code documentation with cross-file references
- Requirements tracing

### Regulatory Documents
- Policy documents with annex retrieval
- Compliance documentation with reference tracking
- Regulation analysis with cross-references

## 🎯 Benefits

1. **Completeness**: Never miss related content when retrieving documents
2. **Context Preservation**: Maintain full context including annexes and references
3. **Traceability**: Track relationships between documents
4. **Efficiency**: Automatic reference resolution without manual lookup
5. **Accuracy**: Ensure users always see the complete picture

## 🔮 Future Enhancements

- [ ] Support for more vector databases (Pinecone, FAISS, Qdrant)
- [ ] Advanced reranking strategies
- [ ] Multi-hop reasoning over reference graphs
- [ ] Visualization of reference relationships
- [ ] Support for images and tables in annexes
- [ ] Incremental updates to the reference graph
- [ ] Query expansion based on definitions
- [ ] Citation generation for retrieved content

## 📝 License

This project is part of the annex-reference-connection repository.

## 🤝 Contributing

Contributions are welcome! Please ensure:
1. Reference detection patterns are comprehensive
2. Metadata schema is properly maintained
3. Tests cover new functionality
4. Documentation is updated

## 📧 Support

For questions or issues, please open an issue on the repository.

---

**Built with ❤️ for better document retrieval and understanding.**
