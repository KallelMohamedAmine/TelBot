# TelBot — Project Context & Memory

> Living document. Update it whenever a decision, constraint, or status changes.
> Purpose: anyone (including a fresh AI session) can read this file and have full
> context without re-explaining the project. Paste relevant sections into new chats.

---

## 0. Snapshot

- **Project:** Private LLM platform for Telnet (internal company use).
- **Author:** 2nd-year software engineering intern.
- **Internship window:** 2026-06-18 → 2026-07-17 (1 month).
- **Hard privacy rule:** No public AI APIs. Everything local via Ollama. Company
  documents, prompts, and code never leave the network.
- **Two mandatory capabilities:**
  1. Private document-based AI assistant (RAG).
  2. Private developer code-generation assistant (VS Code + Ollama).
- **Final deployment target:** supervisor's station — **64GB RAM, RTX 4080 (16GB VRAM)**.
- **Current dev hardware:** ~40GB free disk, 24GB RAM, GPU TBD.
- **RAG languages (confirmed):** English, French, Arabic.

---

## 0b. Ways of working (agreed rules — apply every phase)

Every phase MUST be framed with this structure before work starts:
- Goal of the phase
- Start and end date
- Concrete tasks
- Files/folders likely to be created
- What I should learn during the phase
- Expected deliverable at the end of the phase
- How I know the phase is complete (definition of done)

Coding rules:
- Teaching-first. Explain before and during coding; no blind copy-paste.
- The intern must understand each piece before moving on.
- Explain what code does, why it exists, and the takeaway.
- Stop and explain if the intern is about to copy something they don't understand.
- Follow the plan phase by phase; don't jump ahead.

---

## 1. Hard constraints (do not violate)

- Local LLM only, served through **Ollama**. No OpenAI/Anthropic/etc. at runtime.
- Backend must be **FastAPI**.
- Vector DB must be **Qdrant**.
- Dockerized where realistic.
- Must be deployable, respecting the local/private constraint.
- Buildable by one student in one month.
- Embeddings local if possible (they are — see model strategy).
- VS Code assistant uses an **existing extension** (Continue), not a custom one.
- Author wants to **learn**, not blindly copy code.

---

## 2. Decisions log (ADR-lite)

| # | Decision | Rationale | Status |
|---|----------|-----------|--------|
| 1 | Two models, not one: general model for RAG, coder model for VS Code | Coder models answer document Q&A poorly, esp. multilingual | Decided |
| 2 | RAG chat model: dev = `qwen2.5:7b-instruct`, prod = `qwen2.5:14b-instruct` | 14B fits 4080 (16GB VRAM), better FR/AR quality; 7B for fast dev | Decided |
| 3 | Code model = `deepseek-coder-v2:16b` (supervisor pick) | MoE (2.4B active) → CPU-usable; fits disk; validate vs `qwen2.5-coder:7b` | Decided |
| 4 | Code autocomplete model = `qwen2.5-coder:3b` | Inline completion needs low latency; 16b too slow for tab | Decided |
| 5 | Embeddings = `bge-m3` | Trilingual EN/FR/AR + long context + dense/sparse | Decided |
| 11 | Reranker = `bge-reranker-v2-m3` (stretch) | Boosts multilingual retrieval; Arabic benefits most | Stretch |
| 12 | Optional Arabic normalization at ingestion (alef/hamza, diacritics, tatweel) | Cheap retrieval-quality win for Arabic | Optional |
| 13 | Ingestion runs as FastAPI BackgroundTask with status (pending/processing/done/failed) | Avoid blocking requests; no Celery (overkill for one node) | Decided |
| 14 | Dedup by content hash; delete-before-upsert | Re-uploads must not duplicate vectors | Decided |
| 15 | File validation: max size + allowed MIME types | Stability + security control | Decided |
| 16 | Disable Continue telemetry AND MarkItDown image-LLM path | Both can leak data; required by privacy constraint | Decided |
| 17 | Privacy claim = "no runtime egress" (build-time internet allowed) | Precise and defensible | Decided |
| 18 | Drop autocomplete model + `GET /models` from MVP | Scope control | Decided |
| 19 | Deploy walking skeleton in week 1 | De-risk first-ever deployment early | Decided |
| 20 | Code dev default = `qwen2.5-coder:7b` (deepseek-coder-v2:16b = prod) | Faster dev loop; deepseek slow on CPU | Decided |
| 6 | Frontend = minimal Vite+React+Tailwind; Open WebUI as fallback | Custom UI is time sink; FastAPI RAG is the real deliverable | Decided |
| 7 | VS Code = Continue extension → Ollama | Existing tool, config not code | Decided |
| 8 | Auth + history + Postgres = stretch, not MVP | Schedule risk; one host, one month | Decided |
| 9 | Ollama runs on host (dev); decide containerization on station later | Simplicity + GPU access | Decided |
| 10 | `OLLAMA_MAX_LOADED_MODELS=1` | 24GB RAM can't hold 16b + 7b hot together | Decided |

---

## 3. Model strategy

| Role | Dev model | Prod model (4080) | Disk (Q4) | Notes |
|------|-----------|-------------------|-----------|-------|
| RAG chat | `qwen2.5:7b-instruct` | `qwen2.5:14b-instruct` | ~4.7 / ~9GB | 14B fits 16GB VRAM |
| Code chat/edit | `qwen2.5-coder:7b` (opt) | `deepseek-coder-v2:16b` | ~4.7 / ~9GB | Supervisor pick; fits 4080 |
| Code autocomplete | `qwen2.5-coder:3b` | `qwen2.5-coder:3b` | ~1.9GB | Low latency inline |
| Embeddings | `bge-m3` | `bge-m3` | ~1.2GB | EN/FR/AR; ingestion AND query (must match) |
| Reranker (stretch) | — | `bge-reranker-v2-m3` | ~1.2GB | Multilingual rerank; Arabic gain |

**VRAM note:** 16GB can't hold two 9GB models fully at once. Code model (VS Code)
and chat model (web) rarely run the same instant; 64GB RAM absorbs offload.
Keep `OLLAMA_MAX_LOADED_MODELS=1` unless offload behavior proves otherwise.

**Fallbacks:** code → `qwen2.5-coder:7b`; chat lighter → `llama3.1:8b` /
`qwen2.5:3b-instruct`; very weak HW → `qwen2.5:3b` + `qwen2.5-coder:3b`.

**Budget:** ~17GB models + few GB Docker images → fits 40GB. RAM: serve models
sequentially (Ollama unloads idle ones).

---

## 4. Architecture summary

Three surfaces, one Ollama runtime, single host:

1. **RAG web app:** React → FastAPI → (Qdrant + Ollama).
2. **VS Code assistant:** Continue → Ollama directly (bypasses FastAPI).
3. **Ingestion:** upload → FastAPI → MarkItDown → chunk → embed → Qdrant.

**RAG query flow:** question → embed (`bge-m3`) → Qdrant top-k → prompt with
context → stream answer from `qwen2.5:7b-instruct` → return tokens + sources.

**Components:**
- Frontend: chat, upload, streaming render, source display (dumb client).
- FastAPI: ingestion / retrieval / chat / ollama-client / qdrant-client services.
- Ollama: serves chat, code, embedding models.
- Qdrant: vectors + chunk text + metadata (source, page, chunk_id).
- MarkItDown: file → Markdown.
- Continue + VS Code: developer code assistant.

---

## 5. API surface (FastAPI)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness + Ollama/Qdrant reachable |
| POST | `/documents` | Upload + ingest |
| GET | `/documents` | List docs |
| DELETE | `/documents/{id}` | Remove doc + vectors |
| POST | `/chat` | Streamed answer + sources |
| GET | `/models` | List Ollama models (debug) |

Conventions: Pydantic everywhere; `/chat` streams via SSE; return source chunks
with answers.

---

## 6. Repository structure (target)

```
telbot/
├── docker-compose.yml
├── .env.example
├── README.md
├── PROJECT_CONTEXT.md
├── docs/{architecture, vscode-continue.md, deployment.md}
├── backend/app/{main.py, config.py, api/, services/, core/, tests/}
├── frontend/src/
└── data/   (gitignored: uploads + qdrant volume)
```

---

## 7. MVP vs stretch

**MVP (must build):** Ollama+models, FastAPI (ingest/chat/health), MarkItDown
ingestion, chunk+embed+Qdrant+retrieve, minimal React chat UI with sources,
Continue configured + documented, Docker Compose, docs.

**Stretch (nice to have):** Postgres history, auth/multi-user, citation
highlighting, reranking + hybrid search, OCR, per-doc access scoping,
observability.

---

## 8. 30-day phase tracker

| Phase | Dates | Goal | Deliverable | Status |
|-------|-------|------|-------------|--------|
| 0 Architecture & setup | Jun 18–20 | Approved arch + working stack skeleton | Arch doc + diagrams | In progress |
| 1 RAG backend core | Jun 21–27 | RAG works via API (no UI) | Grounded answer in Swagger | Not started |
| 2 Frontend chat UI | Jun 28–Jul 4 | Usable chat web app | Streaming browser chat | Not started |
| 3 VS Code + hardening | Jul 5–10 | Code assistant + robust API | Working assistant + guide | Not started |
| 4 Dockerize & deploy | Jul 11–14 | One-command deploy | `docker compose up` on station | Not started |
| 5 Docs & report | Jul 15–17 | Presentable project | Report + demo | Not started |

**Build order:** Ollama → Qdrant → `/health` → Ollama client → Qdrant client →
ingestion → `/chat` → React UI → Continue → Docker → deploy → docs.

---

## 9. Risks & mitigations

- Custom UI + first deploy + auth in 30 days → cut auth, minimal UI, Open WebUI fallback.
- CPU latency → dev on 7b/3b, validate 16b on station.
- Scanned PDFs (no OCR) → text docs only in MVP.
- FR/AR retrieval → `bge-m3`, test with real docs early.
- RAM contention → `OLLAMA_MAX_LOADED_MODELS=1`.
- Chunking quality → biggest answer-quality lever; budget tuning time.
- Over-engineering → no k8s/microservices/queue/S3.
- Back-loaded deployment → deploy walking skeleton week 1.
- Privacy leaks → disable Continue telemetry + MarkItDown image-LLM path; verify no runtime egress.
- Re-upload duplicates → hash dedup + delete-before-upsert.
- No RAG quality proof → keep a 10–15 question EN/FR/AR eval set, grade against it.
- Synchronous ingestion → background task + status field.

---

## 10. Open questions (resolve with supervisor)

- [x] Supervisor station specs → 64GB RAM, RTX 4080 (16GB VRAM). OS/disk still TBD.
- [x] Document languages → English, French, Arabic. Formats still TBD.
- [ ] Are Arabic docs text-based or scanned (OCR risk)?
- [ ] Expected number of users / concurrency?
- [ ] Is authentication required for the final delivery or stretch?
- [ ] Any compliance/retention requirements for uploaded docs?
- [ ] **VS Code/Ollama topology: per-developer local Ollama vs shared station Ollama?**
      (Recommendation: RAG = shared station service; code assistant = Ollama local
      to each dev machine, to avoid shared-Ollama auth/exposure.)
- [ ] Is the RAG web app single-user or multi-user for MVP?
- [ ] Dev machine GPU? (decides 7B vs 3B dev loop)

---

## 11. Environment / commands (fill in as you go)

```
# Ollama models pulled:
#   (record exact tags after pulling)
# Qdrant: docker compose service "qdrant" on :6333
# Backend dev: (record run command)
# Frontend dev: (record run command)
```

---

## 12. Changelog

- 2026-06-19 — Initial architecture defined; this file created.
- 2026-06-19 — Station specs confirmed (64GB RAM, RTX 4080); prod RAG model set to
  `qwen2.5:14b-instruct`; languages confirmed EN/FR/AR; added reranker + Arabic
  normalization items.
- 2026-06-19 — Architecture review pass: added background ingestion + status, hash
  dedup, file validation, privacy fixes (Continue telemetry / MarkItDown image-LLM),
  precise "no runtime egress" claim, walking-skeleton-week-1 deploy, RAG eval set;
  dropped autocomplete model + /models from MVP; flagged VS Code/Ollama topology as
  open decision.
```
