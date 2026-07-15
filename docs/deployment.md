# TelBot — Deployment Guide

Operator guide for installing and running TelBot on the company station.

> Scope: single-host, trusted internal network. No public AI APIs at runtime.
> This is a runbook — follow the steps in order.

---

## 1. Overview

TelBot is a private, document-grounded chat assistant. It runs as three
containers (web UI, API, vector database) plus **Ollama on the host** serving
the language and embedding models locally.

```mermaid
flowchart TB
    user["Browser<br/>(employee)"]
    subgraph host["Company station (single host)"]
        subgraph compose["Docker Compose"]
            fe["frontend<br/>nginx + React<br/>:8080"]
            be["backend<br/>FastAPI<br/>:8000"]
            qd[("qdrant<br/>vector DB<br/>:6333")]
        end
        ol["Ollama<br/>(host process)<br/>:11434"]
        data[("./data<br/>uploads + qdrant + telbot.db")]
    end

    user -->|http :8080| fe
    fe -->|/api proxy| be
    be --> qd
    be -->|host.docker.internal| ol
    be --- data
    qd --- data
```



- **frontend** serves the compiled React app and reverse-proxies `/api/`* to the
backend, so the browser only ever talks to one origin (`:8080`).
- **backend** handles ingestion, retrieval, chat streaming, and chat sessions.
- **qdrant** stores document vectors.
- **Ollama** runs on the host (not in Compose) so it can use the GPU directly.

---

## 2. Target machine


| Item    | Recommended (station)                                         |
| ------- | ------------------------------------------------------------- |
| CPU     | Modern multi-core x86-64                                      |
| RAM     | 64 GB                                                         |
| GPU     | NVIDIA RTX 4080 (16 GB VRAM)                                  |
| Disk    | 60 GB+ free (models + images + document data)                 |
| OS      | Linux or Windows with Docker + NVIDIA GPU support for Ollama  |
| Network | Internal only; internet needed **once** to pull images/models |


> Runtime inference is fully local. Internet is required only during the initial
> build/model-pull, not to answer questions.

---

## 3. Prerequisites

Install on the station:

1. **Docker Engine + Docker Compose** (Docker Desktop on Windows).
2. **Ollama** with GPU enabled — verify `ollama` runs and uses the RTX 4080.
3. **Git** (to clone the project).

Confirm these host ports are free: **8080, 8000, 6333, 6334, 11434**.

---

## 4. Models (optimal for this hardware)

Pull these on the host with Ollama. The station has a 16 GB GPU and 64 GB RAM,
so it can run substantially larger models than the development laptop.

### 4.1 Recommended station models


| Role                         | Model                     | Approx. size (Q4) | Why                                                                       |
| ---------------------------- | ------------------------- | ----------------- | ------------------------------------------------------------------------- |
| **Chat (RAG)**               | `qwen2.5:14b-instruct`    | ~9 GB             | Strong multilingual (EN/FR/AR) instruction model; fits 16 GB VRAM         |
| **Embeddings**               | `bge-m3`                  | ~1.2 GB           | Best-in-class trilingual EN/FR/AR; 1024-dim (**do not change** — see 4.3) |
| **Code (VS Code / Phase 3)** | `deepseek-coder-v2:16b`   | ~9 GB             | MoE (~2.4B active) — strong coding, fits the GPU; supervisor's pick       |
| **Reranker (optional)**      | `BAAI/bge-reranker-v2-m3` | ~2.3 GB (HF)      | Multilingual cross-encoder; boosts retrieval quality on GPU               |


```bash
ollama pull qwen2.5:14b-instruct
ollama pull bge-m3
ollama pull deepseek-coder-v2:16b   # VS Code / Continue (see continue-setup.md)
ollama pull qwen2.5-coder:3b        # Continue tab autocomplete
```

### 4.2 VRAM / RAM guidance

- The 16 GB GPU cannot hold two ~9 GB models fully at once. TelBot chat and the
VS Code coder model are rarely used in the same instant; 64 GB RAM absorbs
offload.
- Recommended Ollama setting so models don't fight for VRAM:
  ```bash
  # host environment for Ollama
  OLLAMA_MAX_LOADED_MODELS=1
  ```
- Lighter fallback chat model if latency matters: `qwen2.5:7b-instruct` (~4.7 GB).

### 4.3 Important: embedding model is fixed at 1024 dimensions

`bge-m3` outputs **1024-dim** vectors, and the backend hardcodes this:

- `EMBEDDING_DIM = 1024` in `backend/app/config.py` (no environment variable).
- The Qdrant `documents` collection is created with `size=1024`, `distance=COSINE`.

`**bge-m3` is already the optimal EN/FR/AR embedding choice**, so keep it. If you
ever switch to a different embedding model with a different vector size you must:

1. Edit `EMBEDDING_DIM` in `backend/app/config.py`.
2. Delete/recreate the Qdrant `documents` collection (old vectors are incompatible).
3. Re-ingest all documents.

Do **not** change `EMBED_MODEL` to a non-1024 model without doing the above, or
uploads will fail.

### 4.4 Coding assistant (Continue) — shared station model

The coding model is **not** inside Docker Compose. Developers use it from
**VS Code** (Continue extension).

**Simple rule for everyone:**


| Machine              | Does this                                                                                                                          |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **Company station**  | Pull `deepseek-coder-v2:16b` **once**. Allow LAN access to Ollama port `11434` (internal network only).                            |
| **Developer laptop** | Install VS Code + Continue. Copy `continue/config.yaml`. Set `apiBase` to `http://STATION_IP:11434`. Do **not** download DeepSeek. |


```bash
# On the station only:
ollama pull deepseek-coder-v2:16b
ollama pull qwen2.5-coder:3b
# Allow LAN (trusted network only), then restart Ollama:
#   OLLAMA_HOST=0.0.0.0:11434
```

Plain-language steps, privacy checklist, and troubleshooting:
`[continue-setup.md](continue-setup.md)`.

---

## 5. Deploy with Docker Compose

From the project root:

```bash
git clone <repo-url> telbot
cd telbot

# Ensure Ollama is running on the host with the models pulled (section 4)
docker compose up --build -d
```

Compose starts three services. First build takes a few minutes (frontend npm
build + backend pip install). The backend reaches Ollama through
`host.docker.internal`.


| Service          | URL                                                                | Notes                     |
| ---------------- | ------------------------------------------------------------------ | ------------------------- |
| Chat UI          | [http://localhost:8080](http://localhost:8080)                     | Primary user entry point  |
| API / Swagger    | [http://localhost:8000/docs](http://localhost:8000/docs)           | Interactive API reference |
| Qdrant dashboard | [http://localhost:6333/dashboard](http://localhost:6333/dashboard) | Vector DB admin           |


Check container state:

```bash
docker compose ps
docker compose logs -f backend
```

---

## 6. Configuration

The backend reads settings from environment variables (defaults in
`backend/app/config.py`). In Docker, **Compose already sets** the values below;
override in `docker-compose.yml` for the station.

### 6.1 Set by Compose today


| Variable       | Compose value                       | Meaning                           |
| -------------- | ----------------------------------- | --------------------------------- |
| `QDRANT_URL`   | `http://qdrant:6333`                | Vector DB (internal DNS)          |
| `OLLAMA_URL`   | `http://host.docker.internal:11434` | Ollama on the host                |
| `DATABASE_URL` | `sqlite:////data/telbot.db`         | SQLite sessions (mounted volume)  |
| `FRONTEND_URL` | `http://frontend:80`                | Used by `/health` to probe the UI |


### 6.2 Uses code defaults unless you add them


| Variable               | Default                   | Set on station to…                 |
| ---------------------- | ------------------------- | ---------------------------------- |
| `CHAT_MODEL`           | `qwen2.5:3b-instruct`     | `**qwen2.5:14b-instruct`**         |
| `EMBED_MODEL`          | `bge-m3`                  | keep `bge-m3`                      |
| `COLLECTION_NAME`      | `documents`               | keep unless multi-tenant           |
| `MAX_UPLOAD_SIZE_MB`   | `20`                      | raise if larger docs are needed    |
| `USE_RERANKER`         | `false`                   | `true` to enable reranking (see 9) |
| `RERANK_MODEL`         | `BAAI/bge-reranker-v2-m3` | keep                               |
| `RERANK_DEVICE`        | `cpu`                     | `**cuda`** on the GPU station      |
| `RETRIEVAL_CANDIDATES` | `20`                      | candidates fetched before rerank   |


To set the station chat model, add under the `backend` service environment in
`docker-compose.yml`:

```yaml
    environment:
      QDRANT_URL: http://qdrant:6333
      OLLAMA_URL: http://host.docker.internal:11434
      DATABASE_URL: sqlite:////data/telbot.db
      FRONTEND_URL: http://frontend:80
      CHAT_MODEL: qwen2.5:14b-instruct     # station chat model
```

Then rebuild/restart: `docker compose up -d`.

> CORS note: the backend currently allows only `http://localhost:5173` and
> `http://localhost:8080` (`backend/app/main.py`). If users access the UI by
> machine name or IP (e.g. `http://station:8080`), add that origin there.

---

## 7. Infrastructure & data layout

### 7.1 Containers


| Container  | Image / build                                           | Host port → internal     | Role                                               |
| ---------- | ------------------------------------------------------- | ------------------------ | -------------------------------------------------- |
| `frontend` | build `./frontend` (node:20-alpine → nginx:1.27-alpine) | 8080 → 80                | Serves React app; proxies `/api/` → `backend:8000` |
| `backend`  | build `./backend` (python:3.11-slim)                    | 8000 → 8000              | FastAPI (Uvicorn)                                  |
| `qdrant`   | `qdrant/qdrant:latest`                                  | 6333 → 6333, 6334 → 6334 | Vector database                                    |
| Ollama     | host process (not in Compose)                           | 11434                    | LLM + embeddings                                   |


### 7.2 Persistent data (the `./data` folder — back this up)

All state lives under `./data`, mounted into containers via `./data:/data`:


| Path             | Contents                              | Notes                  |
| ---------------- | ------------------------------------- | ---------------------- |
| `data/qdrant/`   | Vector storage                        | Qdrant persistence     |
| `data/uploads/`  | Uploaded files, named `{sha256}{ext}` | Source documents       |
| `data/telbot.db` | SQLite chat sessions & messages       | Created on first start |


`./data` is **gitignored** — it is runtime state, never committed.

### 7.3 Important files & folders


| Path                                | Purpose                                                     |
| ----------------------------------- | ----------------------------------------------------------- |
| `docker-compose.yml`                | Orchestrates the three containers                           |
| `backend/Dockerfile`                | Slim API image (installs `requirements-docker.txt`)         |
| `backend/requirements-docker.txt`   | Container deps (no reranker/torch)                          |
| `backend/requirements.txt`          | Full local deps (includes `sentence-transformers`)          |
| `backend/requirements-reranker.txt` | Optional reranker dep                                       |
| `backend/app/main.py`               | App wiring, CORS, `/health`                                 |
| `backend/app/config.py`             | All settings + `EMBEDDING_DIM`                              |
| `backend/app/db.py`                 | SQLite engine + `init_db` (auto-creates tables)             |
| `backend/app/api/`                  | Routes: `documents`, `chat`, `sessions`                     |
| `backend/app/services/`             | Ingestion, retrieval, rerank, chat, Ollama & Qdrant clients |
| `frontend/Dockerfile`               | Multi-stage build → nginx                                   |
| `frontend/nginx.conf`               | SPA fallback + `/api/` reverse proxy                        |


### 7.4 Database

- **Engine:** SQLite via SQLAlchemy; file at `data/telbot.db` (Docker: `/data/telbot.db`).
- **Tables (auto-created on startup, no Alembic):**
  - `sessions` — `id`, `title`, `pinned`, `created_at`, `updated_at`
  - `messages` — `id`, `session_id` (FK, cascade delete), `role`, `text`,
  `sources_json`, `mode`, `created_at`
- SQLite fits this single-host, low-concurrency deployment. No separate DB
container is required.

---

## 8. Verification checklist

After `docker compose up -d`:

1. **Containers up:** `docker compose ps` shows `frontend`, `backend`, `qdrant` running.
2. **Health API:**
  ```bash
   curl http://localhost:8000/health
  ```
   Expect `"status":"ok"` with `checks` for `backend`, `qdrant`, `ollama`,
   `frontend` all `"ok"`, and `models.chat` / `models.embed` matching your config.
3. **UI:** open [http://localhost:8080](http://localhost:8080) → the Status panel shows all services green.
4. **End-to-end:** upload a short document → ask a question about it → confirm a
  grounded answer with a source, streamed token-by-token.
5. **Sessions:** the chat appears in the sidebar and survives a page refresh.

---

## 9. Enabling the reranker (optional, GPU , Recommended for better retrieval)

The Docker image excludes reranker dependencies to keep builds fast. To enable
higher-quality multilingual reranking on the station:

1. Add `sentence-transformers` to the backend image — either append it to
  `backend/requirements-docker.txt` or install it in the Dockerfile.
2. Set environment on the `backend` service:
  ```yaml
       USE_RERANKER: "true"
       RERANK_DEVICE: cuda
  ```
3. Ensure the container can access the GPU (NVIDIA Container Toolkit / Docker GPU
  support), or run the backend outside Docker with GPU access.
4. Rebuild: `docker compose up --build -d`.

First run downloads `BAAI/bge-reranker-v2-m3` (~2.3 GB) into the container's HF
cache; inference is local thereafter.

---

## 10. Operations

### Start / stop / restart

```bash
docker compose up -d        # start (build if needed)
docker compose stop         # stop, keep data
docker compose down         # stop and remove containers (data volume persists on disk)
docker compose restart backend
```

### Update to a new version

```bash
git pull
docker compose up --build -d
```

### Logs

```bash
docker compose logs -f backend
docker compose logs -f frontend
```

### Wipe the knowledge base (clean demo)

```bash
# delete vectors
curl -X DELETE http://localhost:6333/collections/documents
# clear uploaded files
rm -f data/uploads/*
```

### Clear chat history

- In the UI: **Settings → delete all chats**, or
- Delete `data/telbot.db` and restart the backend (tables are recreated).

### Backup

Stop the stack and copy the whole `./data` folder (Qdrant + uploads + SQLite).

---

## 11. Troubleshooting


| Symptom                              | Likely cause                                 | Fix                                                                             |
| ------------------------------------ | -------------------------------------------- | ------------------------------------------------------------------------------- |
| Status shows `ollama: unreachable`   | Ollama not running / GPU issue / wrong URL   | Start Ollama on host; confirm `:11434`; keep `host.docker.internal` mapping     |
| Answers are very slow                | Large model cold-start or CPU fallback       | Confirm Ollama uses the GPU; pre-warm the model; consider `qwen2.5:7b-instruct` |
| Upload fails with dimension error    | `EMBED_MODEL` changed to non-1024 model      | Restore `bge-m3`, or follow §4.3 to change dim + recreate collection            |
| UI loads but calls fail              | Accessing via IP/hostname not in CORS        | Add the origin in `backend/app/main.py`                                         |
| `port is already allocated`          | 8080/8000/6333 in use                        | Stop the conflicting process or change the host port mapping                    |
| Backend build pulls huge CUDA wheels | `sentence-transformers` added to Docker deps | Keep it out of `requirements-docker.txt` unless enabling the reranker           |


---

## 12. Known limitations

- **No authentication** — intended for a trusted internal network / single station.
- **Synchronous ingestion** — uploading waits until embedding completes.
- **No in-app document delete** — remove vectors via Qdrant (see §10).
- **VS Code coding assistant (Continue)** is **not** inside Docker Compose.
  - Station: host the heavy model (`deepseek-coder-v2:16b`) with Ollama.
  - Developers: install Continue on their PCs and point `apiBase` at the station.
  - Details: `[continue-setup.md](continue-setup.md)` and sample `[continue/config.yaml](../continue/config.yaml)`.

