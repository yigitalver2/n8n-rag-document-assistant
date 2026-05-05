# n8n RAG Document Assistant

A local Retrieval-Augmented Generation (RAG) system that lets you ingest documents and ask questions about them using n8n workflows, a custom FastAPI service, Qdrant vector database, and OpenAI.

## Architecture

```
User Request
     │
     ▼
 n8n Webhook
     │
     ├── [Ingestion Path]
     │       │
     │       ▼
     │   FastAPI /chunk-text  ──►  Text split into overlapping chunks (100 words, 20 overlap)
     │       │
     │       ▼
     │   OpenAI Embeddings API  (text-embedding-3-small, 1536-dim)
     │       │
     │       ▼
     │   Qdrant  ──►  Upsert vectors into `documents` collection
     │
     └── [Query Path]
             │
             ▼
         OpenAI Embeddings API  (embed the question)
             │
             ▼
         Qdrant  ──►  Vector similarity search, top-3 chunks
             │
             ▼
         OpenAI Chat API  (gpt-4o, context + question)
             │
             ▼
         Answer + source chunks returned
```

### Services

| Service | Port | Role |
|---------|------|------|
| n8n | 5678 | Workflow orchestration, HTTP API surface |
| FastAPI | 8000 | PDF parsing, text chunking |
| Qdrant | 6333 | Vector storage and similarity search |

All three services run as Docker containers and communicate on the internal Docker network.

## Prerequisites

- [Docker](https://www.docker.com/) and Docker Compose
- An [OpenAI API key](https://platform.openai.com/api-keys)

## Setup

**1. Clone the repository**

```bash
git clone <repo-url>
cd n8n-rag-document-assitant
```

**2. Start the stack**

```bash
docker compose up -d
```

This starts n8n at `http://localhost:5678`, Qdrant at `http://localhost:6333`, and FastAPI at `http://localhost:8000`.

**3. Import workflows into n8n**

1. Open `http://localhost:5678`
2. Go to **Workflows → Import from file**
3. Import all three JSON files from the [workflows/](workflows/) folder:
   - `Document Integration Workflow.json`
   - `PDF Integration Workflow.json`
   - `Question Answering Workflow.json`
4. Activate each workflow using the toggle in the top-right corner

**4. Configure OpenAI credentials**

1. In n8n, go to **Credentials → Add credential → HTTP Bearer Auth**
2. Name it `Bearer Auth account`
3. Paste your OpenAI API key as the token
4. Save — this credential is referenced by the OpenAI nodes in both workflows

## Usage

### Ingest a text document

```bash
curl -X POST http://localhost:5678/webhook/ingest-document \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My Document",
    "content": "Paste the full text of your document here..."
  }'
```

Response:
```json
{ "status": "success", "message": "Document ingested successfully" }
```

### Ingest a PDF

```bash
curl -X POST http://localhost:5678/webhook/upload-pdf \
  -F "file=@sample-data/sample-policy.pdf"
```

### Ask a question

```bash
curl -X POST http://localhost:5678/webhook/ask-question \
  -H "Content-Type: application/json" \
  -d '{ "question": "What is the main topic of the document?" }'
```

Response:
```json
{
  "answer": "...",
  "sources": [
    { "chunk_index": 0, "text": "..." },
    { "chunk_index": 1, "text": "..." },
    { "chunk_index": 2, "text": "..." }
  ]
}
```

## Workflow Screenshots

### Document Integration Workflow
![Document Integration Workflow](screenshots/Document%20Integration%20Workflow.png)

### PDF Integration Workflow
![PDF Integration Workflow](screenshots/PDF%20Integration%20Workflow.png)

### Question Answering Workflow
![Question Answering Workflow](screenshots/Question%20Answering%20Workflow.png)

## Project Structure

```
.
├── docker-compose.yml           # All three services
├── fastapi-service/
│   ├── Dockerfile
│   ├── main.py                  # /chunk-text and /upload-pdf endpoints
│   └── requirements.txt
├── workflows/
│   ├── Document Integration Workflow.json
│   ├── PDF Integration Workflow.json
│   └── Question Answering Workflow.json
├── screenshots/                 # Workflow screenshots
└── sample-data/
    └── sample-policy.pdf        # Test PDF for ingestion
```

## How It Works

### Document Ingestion
1. n8n receives text or a PDF via webhook
2. FastAPI splits the content into overlapping word chunks (100 words, 20-word overlap)
3. Each chunk is embedded using OpenAI `text-embedding-3-small`
4. Vectors are upserted into a Qdrant collection called `documents` (cosine similarity, 1536 dimensions). The collection is created automatically on first use.

### Question Answering
1. n8n receives a question via webhook
2. The question is embedded with the same OpenAI model
3. Qdrant returns the 3 most similar chunks
4. The chunks are assembled into a context prompt
5. OpenAI `gpt-4o` generates an answer grounded in that context
6. The answer and source chunks are returned to the caller

## Stopping the Stack

```bash
docker compose down
```

To also delete stored data:

```bash
docker compose down -v
```
