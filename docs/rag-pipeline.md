# RAG Pipeline

## Overview

The RAG (Retrieval-Augmented Generation) pipeline lets Nod answer questions based on documents the user loads via USB. Documents are ingested, chunked, embedded, and stored in ChromaDB. At query time, the user's question is embedded and the most relevant chunks are retrieved to provide context for the LLM.

## Document Ingestion Flow

```
Scan directory for supported files
    |
    v
Extract text from each file
    |
    v
Split text into chunks (512 chars, 50 overlap)
    |
    v
Generate embeddings (all-MiniLM-L6-v2)
    |
    v
Store chunks + embeddings in ChromaDB
```

## Supported File Types

| Extension | Extraction Method |
|---|---|
| `.txt` | Read as plain text (UTF-8) |
| `.md` | Read as plain text (UTF-8) |
| `.pdf` | Extracted with `PyPDF2` |
| `.docx` | Extracted with `python-docx` |

Files with other extensions are skipped. To add support for new file types, see the [Developer Guide](dev-guide.md).

## Chunking

Nod uses LangChain's `RecursiveCharacterTextSplitter`:

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=512,
    chunk_overlap=50,
    separators=["\n\n", "\n", ". ", " ", ""]
)
chunks = splitter.split_text(document_text)
```

### Why These Values

- **512 characters** -- small enough that each chunk is focused on one topic, large enough to contain meaningful context. Fits well within the LLM's context window when retrieving 3 chunks (~1,500 chars total).
- **50 character overlap** -- prevents information loss at chunk boundaries. A sentence that spans two chunks will appear in full in at least one of them.
- **Recursive separators** -- splits on paragraph breaks first, then sentences, then words. This preserves natural text structure.

## Embedding

Embeddings are generated with `sentence-transformers`:

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode(chunks)  # Returns list of 384-dim vectors
```

- **Model:** all-MiniLM-L6-v2
- **Dimensions:** 384
- **Similarity metric:** Cosine similarity
- The model is loaded once and kept in memory for both ingestion and query-time embedding.

## ChromaDB Storage

ChromaDB provides persistent vector storage with built-in HNSW indexing.

### Collection Configuration

```python
import chromadb

client = chromadb.PersistentClient(path="data/chromadb")
collection = client.get_or_create_collection(
    name="documents",
    metadata={"hnsw:space": "cosine"}
)
```

- **Persistent storage** -- the database is saved to `data/chromadb/` and survives restarts.
- **HNSW index** -- Hierarchical Navigable Small World graph for fast approximate nearest-neighbor search. ChromaDB configures this automatically.
- **Cosine similarity** -- set via `hnsw:space` metadata. Matches the similarity metric that all-MiniLM-L6-v2 was trained with.

### Adding Documents

```python
collection.add(
    ids=[f"{filename}_chunk_{i}" for i in range(len(chunks))],
    documents=chunks,
    embeddings=embeddings.tolist(),
    metadatas=[{"source": filename} for _ in chunks]
)
```

Each chunk gets a unique ID based on filename and index. The source filename is stored as metadata for traceability.

## Retrieval

At query time, the user's transcribed question is embedded and used to search ChromaDB:

```python
query_embedding = model.encode([question])
results = collection.query(
    query_embeddings=query_embedding.tolist(),
    n_results=3
)
chunks = results["documents"][0]
```

### Parameters

- **top-k = 3** -- retrieves the 3 most relevant chunks. This provides enough context without overwhelming the LLM's context window or diluting relevance.

### Context Formatting

Retrieved chunks are formatted into the LLM prompt:

```python
context = "\n\n---\n\n".join(chunks)
prompt = f"Context:\n{context}\n\nQuestion: {question}"
```

Chunks are separated by `---` dividers so the LLM can distinguish between different source passages. The full prompt is then wrapped in ChatML format (see [Models](models.md)).

## USB Auto-Ingestion Workflow

1. User inserts a USB drive containing documents.
2. The USB monitor (daemon thread) detects the new block device.
   - On Linux: `pyudev` monitors for USB storage events.
   - On dev machines: a folder-watch on a configured directory.
3. The USB drive is mounted (Linux) or the watch folder is scanned.
4. All supported files are passed to the ingestion pipeline.
5. The LED blinks during ingestion to indicate processing.
6. After ingestion completes, the LED turns off and the system returns to idle.
7. Previously ingested files are tracked by filename hash to avoid duplicate processing.

### Deduplication

Files are tracked by a SHA-256 hash of their contents. If a file with the same hash has already been ingested, it is skipped. This prevents duplicate chunks when the same USB drive is inserted multiple times.
