# Setup Guide - Annex-Reference Linking RAG System

This guide will walk you through setting up and using the Annex-Reference Linking RAG System.

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git
- (Optional) OpenAI API key for production embeddings

## 🚀 Installation Steps

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd annex-reference-connection
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

**Note**: The installation may take a few minutes as it includes packages for embeddings, vector storage, and NLP.

### Step 4: Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your configuration
nano .env  # or use your preferred editor
```

If using OpenAI embeddings, add your API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

## 🧪 Verify Installation

Run the test suite to verify everything is working:

```bash
python tests/test_reference_detection.py
```

You should see:
```
TEST RESULTS: 6 passed, 0 failed
```

## 📊 Quick Start - Complete Workflow

### Option 1: Using Simple Embeddings (No API Key Required)

Perfect for testing and development:

```bash
# 1. Ingest the document corpus
python src/main.py --mode ingest --embedding-provider simple

# 2. View statistics
python src/main.py --mode stats

# 3. Try a query
python src/main.py --mode query --query "What are the conditions precedent?"
```

### Option 2: Using OpenAI Embeddings (Recommended for Production)

Requires OpenAI API key:

```bash
# 1. Ensure OPENAI_API_KEY is set in .env
echo $OPENAI_API_KEY  # Should display your key

# 2. Ingest with OpenAI embeddings
python src/main.py --mode ingest --embedding-provider openai

# 3. Query the system
python src/main.py --mode query \
    --query "What are the financial covenants?" \
    --top-k 5
```

### Option 3: Using HuggingFace Embeddings (Open Source)

Free and runs locally:

```bash
# 1. Ingest with HuggingFace embeddings
python src/main.py --mode ingest --embedding-provider huggingface

# 2. Query the system
python src/main.py --mode query --query "What happens during market disruption?"
```

## 🎓 Understanding the System

### What Happens During Ingestion?

1. **Document Processing**: Reads all markdown files from the corpus
2. **Reference Detection**: Identifies all references (clauses, schedules, definitions)
3. **Reference Graph Building**: Creates a network of document relationships
4. **Chunking**: Splits documents into semantic chunks
5. **Embedding Generation**: Converts text to vector embeddings
6. **Storage**: Stores in ChromaDB vector database with metadata

**Time**: First ingestion takes 2-10 minutes depending on:
- Corpus size (51 documents in this case)
- Embedding provider (simple < huggingface < openai)
- Hardware

### What Happens During Query?

1. **Query Embedding**: Converts your query to a vector
2. **Semantic Search**: Finds top-K most similar chunks
3. **Reference Expansion**: Automatically retrieves:
   - Referenced documents (schedules, annexes)
   - Referencing documents (what cites this content)
   - Relevant definitions
4. **Context Assembly**: Combines all into a cohesive response

**Time**: Queries typically take 1-3 seconds

## 📚 Example Queries

Try these queries to see the system in action:

### 1. Query About Conditions Precedent
```bash
python src/main.py --mode query \
    --query "What are the conditions precedent for initial utilisation?"
```

**What to expect**: The system will retrieve:
- Clause 5 (Conditions of Utilisation)
- Schedule 2 (Conditions Precedent) - the annex
- Related definitions

### 2. Query About Market Disruption
```bash
python src/main.py --mode query \
    --query "What happens if there's a market disruption?"
```

**What to expect**:
- Clause 15 (Market Disruption)
- Related interest rate clauses
- Definitions of relevant terms

### 3. Definition Lookup
```bash
python src/main.py --mode query \
    --query "What is an Acceptable Bank?"
```

**What to expect**:
- The definition from Clause 1
- All places where "Acceptable Bank" is referenced

### 4. Comparing With/Without Reference Expansion

Without expansion:
```bash
python src/main.py --mode query \
    --query "What are the timetables for loan drawdown?" \
    --no-expansion
```

With expansion (default):
```bash
python src/main.py --mode query \
    --query "What are the timetables for loan drawdown?"
```

**Compare**: The second query includes Schedule 9 (Timetables) automatically!

## 🔧 Programmatic Usage

### Basic Python Usage

```python
from src.main import AnnexReferenceRAGPipeline

# Initialize
pipeline = AnnexReferenceRAGPipeline()

# Ingest (one-time)
pipeline.ingest_corpus()

# Query
result = pipeline.query(
    query="What are the financial covenants?",
    top_k=3,
    enable_expansion=True
)

# Access results
print(f"Found {len(result.primary_chunks)} primary chunks")
print(f"Found {len(result.referenced_chunks)} referenced annexes")
print(f"\nCombined context:\n{result.combined_context}")
```

### Advanced Usage - Custom Configuration

```python
from src.main import AnnexReferenceRAGPipeline
from src.config import ChunkingConfig, RetrievalConfig

# Custom chunking
chunking_config = ChunkingConfig()
chunking_config.CHUNK_SIZE = 2048  # Larger chunks
chunking_config.CHUNK_OVERLAP = 400

# Custom retrieval
retrieval_config = RetrievalConfig()
retrieval_config.TOP_K = 10  # More results
retrieval_config.MAX_EXPANSION_DEPTH = 3  # Deeper reference traversal

# Initialize with custom configs
pipeline = AnnexReferenceRAGPipeline(
    chunking_config=chunking_config,
    retrieval_config=retrieval_config,
)
```

## 🐛 Troubleshooting

### Issue: "chromadb not found"
```bash
pip install chromadb
```

### Issue: "openai not found" (when using OpenAI embeddings)
```bash
pip install openai
```

### Issue: "OPENAI_API_KEY not set"
1. Create `.env` file from `.env.example`
2. Add your OpenAI API key
3. Verify: `cat .env | grep OPENAI_API_KEY`

### Issue: Slow embedding generation with HuggingFace
This is normal for first run as it downloads the model (~1GB).
Subsequent runs will be faster.

### Issue: "No module named 'src'"
Make sure you're running from the project root directory:
```bash
cd /path/to/annex-reference-connection
python src/main.py --mode query --query "test"
```

### Issue: Vector store not found when querying
You need to ingest first:
```bash
python src/main.py --mode ingest --embedding-provider simple
```

## 📖 Next Steps

1. **Explore Examples**: Run `python src/example_usage.py` to see all features
2. **Read Documentation**: Check `README.md` for detailed architecture
3. **Customize**: Modify patterns in `src/config.py` for your use case
4. **Integrate**: Use the pipeline in your own applications

## 💡 Tips for Best Results

### 1. Choose the Right Embedding Provider

- **Simple**: Fast, no API key, good for testing
- **HuggingFace**: Open source, runs locally, good quality
- **OpenAI**: Best quality, requires API key and costs money

### 2. Tune Chunking Parameters

For legal documents (like this corpus):
- Larger chunks (1024-2048 tokens) preserve context
- Higher overlap (200-400 tokens) ensures references aren't split

### 3. Adjust Retrieval Settings

- More initial results (`--top-k 10`) for comprehensive answers
- Reference expansion ON for complete context
- Reference expansion OFF for faster, focused results

### 4. Monitor Costs (if using OpenAI)

Embedding costs for this corpus (~51 documents):
- One-time ingestion: ~$0.50-$1.00
- Per query: ~$0.001-$0.01

## 🎯 Use Cases

This system works great for:

1. **Legal Document Analysis**
   - Contract review with automatic schedule retrieval
   - Clause interpretation with definitions
   - Cross-reference resolution

2. **Technical Documentation**
   - API docs with endpoint linking
   - Code documentation with cross-file references
   - Requirements tracing

3. **Regulatory Compliance**
   - Policy documents with annex retrieval
   - Regulation analysis with cross-references

## 📞 Support

If you encounter issues:
1. Check this guide
2. Review the README.md
3. Run tests: `python tests/test_reference_detection.py`
4. Open an issue on GitHub

---

**Happy querying! 🚀**
