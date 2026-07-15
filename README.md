# TelBot

Private document assistant for Telnet. Upload company files, ask questions in a
chat, and get answers grounded in those documents — all on a local machine via
**Ollama**. No public AI APIs; documents and prompts stay on the network.

Built as a one-month internship project (June–July 2026) for a single-host
enterprise station.

---

## What it does

- **Upload** PDFs, Word, PowerPoint, Excel, Markdown, and text (up to 20 MB)
- **Ask questions** in a streaming chat UI (English, French, Arabic embeddings)
- **See sources** when the answer comes from your documents (hidden for general chat)
- **Keep conversations** in a sidebar (pin, delete, clear all) — stored in SQLite
- **Check system status** from the UI (backend, Qdrant, Ollama, frontend)
- **Private code generation** in VS Code (Continue → Ollama) — see below

---

## Stack


| Layer            | Technology                                                          |
| ---------------- | ------------------------------------------------------------------- |
| UI               | React (Vite) + Tailwind                                             |
| API              | FastAPI + Uvicorn                                                   |
| Vectors          | Qdrant                                                              |
| LLM / embeddings | Ollama (`qwen2.5:3b-instruct` chat by default, `bge-m3` embeddings) |
| Chat history     | SQLite (SQLAlchemy)                                                 |
| Packaging        | Docker Compose (Qdrant + backend + frontend); Ollama on the host    |


Optional reranking (`sentence-transformers`) exists in code but is **off by
default** and excluded from the Docker image to keep builds fast.

---

## Private code generation (VS Code + Continue)

TelBot also includes a **coding assistant** for developers (explain code, edit,
autocomplete). It does **not** use the web API or Docker — only VS Code + the
Continue extension + Ollama.

```text
Document chat:    Browser  →  TelBot (Docker)  →  Ollama
Code assistant:   VS Code  →  Continue         →  Ollama
```

Developers get DeepSeek quality **without** downloading it on their laptops. Traffic stays on the company LAN; nothing goes to public AI APIs.


| File                                               | Purpose                                                                  |
| -------------------------------------------------- | ------------------------------------------------------------------------ |
| `[continue/config.yaml](continue/config.yaml)`     | Sample Continue settings (copy + change `apiBase`)                       |
| `[docs/continue-setup.md](docs/continue-setup.md)` | Full simple guide: station steps, laptop steps, privacy, troubleshooting |


---

## Repository layout

```
├── backend/           # FastAPI app (ingest, chat, sessions, health)
├── frontend/          # React chat UI (nginx in Docker)
├── continue/          # Sample Continue (VS Code) config for local Ollama
├── docs/              # Architecture, deployment, Continue guide, report PDF
├── data/              # Runtime only (gitignored): uploads, Qdrant, telbot.db
├── docker-compose.yml
└── .env.example
```

---

## Prerequisites

1. **Docker Desktop** (or Docker Engine + Compose)
2. **Ollama** installed on the host, with models pulled:
  ```bash
   ollama pull bge-m3
   ollama pull qwen2.5:3b-instruct
  ```
3. For local (non-Docker) backend/frontend work: **Python 3.11+** and **Node.js 20+**

---

## Quick start (Docker — recommended demo)

Ollama must already be running on the host (`ollama serve` or the Ollama app).

```bash
docker compose up --build
```


| Service          | URL                                                                |
| ---------------- | ------------------------------------------------------------------ |
| Chat UI          | [http://localhost:8080](http://localhost:8080)                     |
| API / Swagger    | [http://localhost:8000/docs](http://localhost:8000/docs)           |
| Qdrant dashboard | [http://localhost:6333/dashboard](http://localhost:6333/dashboard) |


Compose starts **Qdrant**, **backend**, and **frontend**. The backend reaches
Ollama through `host.docker.internal`.

**Smoke test:** open the UI → upload a short PDF or `.md` → ask a question about
it → confirm sources appear → open **Status** and check services are healthy.

---

## Local development

Useful when iterating on the API or UI without rebuilding images.

**1. Qdrant**

```bash
docker compose up qdrant
```

**2. Backend**

```bash
cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env   # then adjust CHAT_MODEL if needed
uvicorn app.main:app --reload
```

API: [http://localhost:8000](http://localhost:8000)

**3. Frontend**

```bash
cd frontend
npm install
npm run dev
```

UI: [http://localhost:5173](http://localhost:5173) (talks to `http://localhost:8000` by default)

---

## Configuration

Copy `.env.example` to `backend/.env` for local runs. Important variables:


| Variable          | Role                 | Typical local value                                   |
| ----------------- | -------------------- | ----------------------------------------------------- |
| `QDRANT_URL`      | Vector DB            | `http://localhost:6333`                               |
| `OLLAMA_URL`      | LLM server           | `http://localhost:11434`                              |
| `EMBED_MODEL`     | Embeddings           | `bge-m3`                                              |
| `CHAT_MODEL`      | Chat model           | `qwen2.5:3b-instruct` (laptop); larger on GPU station |
| `COLLECTION_NAME` | Qdrant collection    | `documents`                                           |
| `DATABASE_URL`    | Session DB           | `sqlite:///../data/telbot.db`                         |
| `USE_RERANKER`    | Cross-encoder rerank | `false` unless GPU + deps installed                   |
| `FRONTEND_URL`    | Health probe for UI  | `http://localhost:5173`                               |


In Docker, Compose sets `QDRANT_URL`, `OLLAMA_URL`, `DATABASE_URL`, and
`FRONTEND_URL` for you. Persist data under `./data` (uploads, Qdrant storage,
`telbot.db`).

---

## How a question is answered

1. The question is embedded with `bge-m3` and searched in Qdrant.
2. Weak matches are filtered; optional reranker can reorder candidates.
3. If the question looks document-related, the model answers from retrieved
  chunks (**grounded**). Otherwise it may answer generally (**general** — no
   sources shown).
4. Tokens stream to the UI over NDJSON (`POST /chat/stream`).
5. If a chat session exists, the turn is saved to SQLite.

Upload flow: file → text extraction (MarkItDown; Markdown read directly) →
chunk → embed → upsert into Qdrant. Duplicate content (same hash) is reported
as already present.

---

## Main API routes


| Method                  | Path           | Purpose                                  |
| ----------------------- | -------------- | ---------------------------------------- |
| `GET`                   | `/health`      | Backend, Qdrant, Ollama, frontend checks |
| `POST`                  | `/documents`   | Upload and ingest                        |
| `POST`                  | `/chat/stream` | Streaming chat (UI)                      |
| `POST`                  | `/chat`        | Non-streaming chat                       |
| `GET/POST/PATCH/DELETE` | `/sessions`    | Conversation history                     |


Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Privacy

- Runtime answers use **local Ollama only** — no OpenAI/Anthropic calls from the app.
- Docker **build** may download packages from the internet; that is separate from
runtime inference.
- There is **no authentication** in this version. Treat it as a trusted LAN /
single-station tool.

---

## Known limits

- Scanned/image-only PDFs are not OCR’d (text-based docs only).
- Ingestion is synchronous (upload waits until embedding finishes).
- No in-app “delete document” yet — clear vectors via Qdrant or wipe
`data/qdrant` / the `documents` collection for a clean demo.
- Continue runs outside Docker (per developer VS Code); see the setup guide.

---

## Further reading

- [Architecture & plan](docs/ARCHITECTURE.md) — design rationale and internship scope
- [Deployment guide](docs/deployment.md) — station install & runbook
- [Continue / VS Code setup](docs/continue-setup.md) — private coding assistant
- Swagger UI — live API reference when the backend is running

---

## Author

**Kallel Mohammed Amine** : software engineering internship at Telnet  
Period: 18 June – 17 July 2026