# TelBot — Private LLM Platform for Telnet

**Project deliverable: architecture, design, and plan**
Prepared by: Kallel Mohammed Amine  ·  Internship: 18 June → 17 July 2026  ·  Version 1.0

---

## 1. What we are building (in one paragraph)

TelBot is a **private AI platform that runs entirely inside Telnet**, with no
connection to public AI services. It has two parts:

1. A **document assistant**: employees upload company documents and ask questions
   in a chat window. The system answers using the company's own documents.
2. A **coding assistant**: developers get AI help (writing, explaining, fixing
   code) directly inside their code editor (VS Code).

The key promise: **company documents, questions, and code never leave Telnet's
network.** Everything runs on a company machine.

---

## 2. Why it is built this way (the core constraint)

Telnet cannot use public AI tools (like the public ChatGPT) because company data
would be sent to outside servers. TelBot solves this by running the AI **locally**
on a company computer using a tool called **Ollama**. Because the AI lives on the
company's own machine, no data ever has to go to the internet to get an answer.

---

## 3. Goals and scope

### What we will deliver (the core project)

| # | Capability | Result |
|---|-----------|--------|
| 1 | Document assistant | Upload documents, ask questions, get answers based on them |
| 2 | Coding assistant | AI help inside VS Code, fully local |
| 3 | Packaged & deployable | Runs on the company station with a single command |

### What is intentionally left for later (not in this version)

User accounts and logins, saved chat history, advanced search tuning, support for
scanned/image documents, usage dashboards. These are noted as **future
improvements** so the first version stays focused and reliable.

---

## 4. The big picture (how everything connects)

Everything runs on **one computer**. Think of it as one engine (the AI) with two
separate doors leading to it.

```mermaid
flowchart TB
    subgraph machine["One company computer — no internet access needed to answer"]
        backend["Backend\n(the manager)"]
        qdrant[("Document Memory\n(Qdrant)")]
        ollama["AI Engine\n(Ollama)"]
    end
    website["Web chat\n(employees)"] --> backend
    backend --> qdrant
    backend --> ollama
    vscode["VS Code\n(developers)"] --> ollama
```

- **Door 1 — the website:** employees chat through a web page. Their questions go
  to the backend, which looks up the right documents and asks the AI to answer.
- **Door 2 — VS Code:** developers get coding help that talks straight to the AI
  engine.
- Both doors use the same local AI engine. **No door leads to the internet.**

---

## 5. The pieces and what each one does

| Piece | Plain-language job |
|-------|--------------------|
| **Ollama** | The engine that runs the AI on the company machine (no internet) |
| **AI models** | The "brains" Ollama runs: one for chatting, one for code |
| **Backend (FastAPI)** | The manager: receives requests and coordinates everything |
| **Qdrant** | A smart memory that finds text by *meaning*, not exact words |
| **MarkItDown** | A converter that turns documents (PDF, Word...) into clean text |
| **Web app (React)** | The chat page that employees see and use |
| **VS Code + Continue** | The code editor with the AI helper plugged in |
| **Docker** | Packaging that lets the whole system run the same on any machine |

---

## 6. How it works — three simple workflows

### Workflow A — Uploading a document

```mermaid
flowchart LR
    A["Employee uploads a document"] --> B["Backend receives it"]
    B --> C["Convert to clean text"]
    C --> D["Split into small pieces"]
    D --> E["Turn each piece into\nsearchable form"]
    E --> F[("Store in Document Memory")]
```

The document is broken into small pieces and stored in a way the system can
search later. The employee just sees the status change to "ready."

### Workflow B — Asking a question (the main feature)

```mermaid
sequenceDiagram
    participant U as Employee
    participant B as Backend
    participant M as Document Memory
    participant A as AI Engine
    U->>B: Asks a question
    B->>M: Find the most relevant document pieces
    M-->>B: Returns the matching pieces
    B->>A: "Answer using only these pieces"
    A-->>B: Writes the answer
    B-->>U: Answer + which document it came from
```

**The important idea:** the AI does not memorize company documents. The backend
finds the relevant pieces and hands them to the AI at the last moment. The AI
simply reads those pieces and phrases the answer. This is why answers are based on
real company documents and always show their source.

### Workflow C — Coding help in VS Code

```mermaid
sequenceDiagram
    participant D as Developer
    participant C as VS Code (Continue)
    participant A as AI Engine
    D->>C: "Explain / refactor this code"
    C->>A: Sends the code
    A-->>C: Returns the suggestion
    C-->>D: Shows it in the editor
```

This part is separate and simple. It does not touch the documents or the backend.
It connects the code editor directly to the local AI engine.

---

## 7. Design decisions and constraints

### Hardware

| Where | Specs |
|-------|-------|
| Development (intern laptop) | ~24 GB RAM, ~40 GB free disk |
| Production (supervisor station) | 64 GB RAM, RTX 4080 graphics card |

### AI models chosen

We use **separate models for separate jobs**, because a model built for code is
not the best at answering document questions, especially in multiple languages.

| Job | Model (development) | Model (production) | Why |
|-----|--------------------|--------------------|-----|
| Document chat | qwen2.5:7b-instruct | qwen2.5:14b-instruct | Handles English, French, Arabic well |
| Code help | qwen2.5-coder:7b | deepseek-coder-v2:16b | Strong at code; bigger model on the powerful station |
| Search/meaning | bge-m3 | bge-m3 | Works across English, French, and Arabic |

**Language requirement:** the document assistant must handle **English, French,
and Arabic**. The chosen models and search component support all three.

### Privacy guarantee (stated precisely)

- No company data is sent to any public AI service.
- The system needs the internet only while being *installed* (to download
  software and models), **not while answering questions**.
- Built-in data-sharing features of third-party tools are turned off.

---

## 8. API endpoints (the backend's menu of actions)

These are the actions the backend offers. The web app uses them behind the scenes.

| Action | Address | What it does |
|--------|---------|--------------|
| Health check | `GET /health` | Confirms the system is running |
| Upload document | `POST /documents` | Adds a document and prepares it for search |
| List documents | `GET /documents` | Shows which documents are available |
| Remove document | `DELETE /documents/{id}` | Deletes a document and its stored pieces |
| Ask a question | `POST /chat` | Returns an answer plus its document sources |

The backend automatically generates an interactive page (Swagger) where every
action can be tested directly, before the website even exists.

---

## 9. Project structure (folders and files)

```text
telbot/
├── docker-compose.yml        # one file to run the whole system
├── README.md                 # how to install and run
├── docs/
│   ├── ARCHITECTURE.md        # this document
│   ├── vscode-continue.md     # how to set up the coding assistant
│   └── deployment.md          # how to deploy on the station
├── backend/                  # the manager (FastAPI)
│   ├── Dockerfile             # how to package the backend
│   └── app/
│       ├── main.py            # entry point + available actions
│       ├── api/               # the endpoints (upload, chat, health)
│       ├── services/          # the real work (ingest, search, chat)
│       └── core/              # shared helpers (chunking, prompts)
├── frontend/                 # the chat website (React)
│   ├── Dockerfile
│   └── src/
└── data/                     # uploaded files + memory storage (kept safe)
```

---

## 10. Docker and deployment setup

### What Docker does for us

Docker puts each part of the system into a sealed "box" that carries everything it
needs to run. This removes the classic "works on my machine but not on yours"
problem. The station does not need anything pre-installed except Docker itself.

### What runs where

```mermaid
flowchart TB
    subgraph station["Company station"]
        subgraph compose["Started together with one command"]
            be["Backend box"]
            qd["Document Memory box"]
            fe["Website box"]
        end
        ol["AI Engine (Ollama)\nruns directly to use the graphics card"]
        vol[("Saved data:\ndocuments + memory")]
    end
    be --> qd
    be --> ol
    qd --> vol
```

- The **backend, document memory, and website** run as Docker boxes, started
  together with a single command (`docker compose up`).
- The **AI Engine (Ollama)** runs directly on the machine so it can use the
  powerful graphics card for speed.
- **Saved data** (uploaded documents and the searchable memory) is stored on the
  real disk, so it survives even if the boxes are restarted.

### Packaged vs deployed

- **Packaged (dockerized):** the system is bundled into boxes. This is done and
  tested on the intern's laptop first.
- **Deployed:** those same boxes are copied to the company station and started
  there for real use. Because the system is packaged, deployment is essentially
  running the same single command in the new location.

---

## 11. 30-day plan (high level)

| Phase | Dates | Goal | Result |
|-------|-------|------|--------|
| 0 — Setup & architecture | 18–20 Jun | Approve design, install AI engine, run a test box | This document + working basics |
| 1 — Core engine | 21–27 Jun | Document upload + question answering working | Ask a question, get a real answer |
| 2 — Website | 28 Jun–4 Jul | Build the chat web page | Usable chat in a browser |
| 3 — Coding assistant | 5–10 Jul | Set up and document VS Code helper | Working code assistant + guide |
| 4 — Packaging & deployment | 11–14 Jul | Run the whole system on the station | One-command deployment |
| 5 — Documentation & demo | 15–17 Jul | Final docs, report, presentation | Presentable, defensible project |

---

## 12. Known risks and how we handle them

| Risk | How we handle it |
|------|------------------|
| AI may be slow on the laptop | Develop with smaller models; use the powerful station for the real thing |
| Scanned/image documents are hard to read | First version supports text documents only |
| First-time deployment surprises | Test deployment early, in week 1, not at the end |
| Doing too much in one month | Strict focus on the core features; extras clearly marked "later" |
| Answer quality across 3 languages | A small test set of questions in each language to check quality |

---

## 13. Summary

TelBot is a private, on-premise AI platform with two clear features: a document
question-answering assistant and a coding assistant, both running locally with no
data leaving the company. The architecture is deliberately simple: one machine,
one AI engine, two entry points. The plan is realistic for one month, with extras
clearly separated from the must-haves.
