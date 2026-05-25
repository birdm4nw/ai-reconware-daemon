# Prompt: Generate ReconWare Documentation

Copy everything below the line into a fresh Claude conversation.

---

You are a senior software engineer and technical writer producing the final academic documentation for an AI course capstone project. The project is **ReconWare**, an AI-powered malware analysis platform. The documentation will be graded as 40% of the final grade. Write **everything in English**, in a professional but accessible academic tone — clear, factual, and structured.

## Output format

Produce a single, well-structured Markdown document (`docs/ReconWare-Documentation.md`) covering all 15 sections listed below. For diagrams, use **Mermaid syntax inside fenced code blocks** (```mermaid). Use tables for data dictionaries, requirements, endpoints, and test plans. Use H2 (`##`) for each major section and H3 (`###`) for subsections. Aim for roughly 6,000–9,000 words total — substantive but not bloated.

## Project background (use this verbatim — it is the source of truth)

### What ReconWare is
ReconWare is a full-stack web platform that classifies binary executables as malicious or benign using an ensemble of three Convolutional Neural Networks trained on the **MalDeb** dataset (Windows PE binaries visualized as grayscale images per Nataraj et al., 2011). For each upload, the platform produces:
1. A primary verdict (malicious/benign) with confidence and per-model breakdown
2. An optional deep-dive static analysis (strings, entropy, YARA-style heuristic rules, file metadata) with an LLM-generated executive summary
3. Real-time Telegram notifications to the analyst, including the binary's grayscale visualization
4. A natural-language Telegram bot for ad-hoc queries (`/recent`, "show me this week's malicious files", etc.)

Authentication is enforced via two-step MFA (username + password → TOTP code from an authenticator app → JWT, with a short-lived pre-auth token in between).

### Tech stack
| Layer | Technology |
|---|---|
| ML training | Python 3.11, TensorFlow 2.16+, Keras, scikit-learn, NumPy, Pillow |
| Backend API | Python 3.11, Flask 3, SQLAlchemy 2, Flask-Migrate (Alembic), psycopg2, Gunicorn |
| Auth | PyJWT, bcrypt, pyotp, qrcode |
| Static analysis tools | python-magic, hashlib, custom YARA-style heuristics, string extraction |
| Agent LLM | Ollama (llama3.2:3b) — local; graceful fallback to static-only when unavailable |
| Telegram bot | python-telegram-bot 22 (long polling) |
| Frontend | React 18, TypeScript 5, Vite 5, TailwindCSS 3, Recharts, Lucide icons, Axios |
| Web server (frontend) | nginx (Alpine) |
| Database | PostgreSQL 16 (Azure Flexible Server, Burstable B1ms) |
| Object storage | Azure Blob Storage (Standard LRS) |
| Container runtime | Docker, deployed to Azure Container Apps |
| CI/CD | Local `docker push` + `az containerapp update` (no GitHub Actions — manual flow documented) |

### Dataset (MalDeb — IEEE DataPort)
- 10,424 benign + 10,424 malicious **Windows PE** binaries visualized as grayscale PNG images
- Sources for malicious: Malware-Repo, TheZoo, Malware Bazaar, Malware Database, TekDefense
- Sources for benign: Windows 10/11 system applications, SourceForge, PortableFreeware, CNET, FileForum
- All samples validated via VirusTotal
- Technique: each byte of the binary becomes one pixel value; the byte stream is square-padded then resized to 224×224×3
- Collectors: Septiyani & Khairul (ITB, 2022); Prastiyo (ITB, 2023)
- Split: 70% train / 15% val / 15% test, stratified, seed=42
- Train: 14,593 images | Val: 3,127 | Test: 3,128
- Known limitation: **Windows PE only** — model does not generalize to ELF, Mach-O, installers (NSIS/InnoSetup produce false positives on the benign set)

### Models trained (use these exact metrics in the Results section)
| Model | Test accuracy | Notes |
|---|---|---|
| CustomCNN (from scratch) | 96.0% | 4 conv blocks + dense head |
| ResNet50 (ImageNet pretrained, fine-tuned) | 90.9% | top layers retrained |
| EfficientNetB0 (ImageNet pretrained, fine-tuned) | 94.5% | top layers retrained |
| **Ensemble** (mean of softmax) | Used in production | verdict = malicious if mean ≥ 0.5 |

Metrics computed on test set: accuracy, precision, recall, F1, AUC-ROC, confusion matrix. Augmentation: random horizontal/vertical flips, brightness jitter. Class balance: dataset is perfectly balanced (10,424 vs 10,424), no resampling needed.

### Database schema (PostgreSQL)

```
binary_files
  id                UUID PK
  filename          VARCHAR
  sha256            VARCHAR(64) UNIQUE
  file_size         BIGINT
  blob_url          TEXT     -- Azure Blob URL
  provenance        TEXT     -- analyst-provided source
  analyst_notes     TEXT
  submitted_at      TIMESTAMP

analyses
  id                UUID PK
  file_id           UUID FK → binary_files.id
  verdict           VARCHAR  -- 'malicious' | 'benign'
  confidence        FLOAT    -- 0..1
  ensemble_score    FLOAT
  model_scores      JSONB    -- {"CustomCNN": 0.81, "ResNet50": 0.60, "EfficientNetB0": 0.76}
  created_at        TIMESTAMP

deep_dives
  id                UUID PK
  analysis_id       UUID FK → analyses.id
  strings_found     JSONB    -- notable suspicious strings
  yara_matches      JSONB    -- [{rule, description, matched_patterns}]
  entropy           FLOAT    -- 0..8
  file_type         VARCHAR
  agent_summary     TEXT     -- LLM-generated executive summary
  impact_assessment TEXT     -- LLM-generated risk explanation
  created_at        TIMESTAMP

users
  id                UUID PK
  username          VARCHAR UNIQUE
  password_hash     VARCHAR  -- bcrypt
  totp_secret       VARCHAR(32)  -- base32
  created_at        TIMESTAMP
```

### REST API surface

All endpoints under `/api`. Protected endpoints require `Authorization: Bearer <JWT>`.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | public | Liveness + DB ping |
| POST | `/auth/credentials` | public | Step 1: username + password → `pre_auth_token` (5 min TTL, scope=pre_auth) |
| POST | `/auth/totp` | pre_auth | Step 2: `pre_auth_token` + TOTP code → full JWT (12h) |
| GET | `/me` | JWT | Current user info |
| POST | `/upload` | JWT | multipart upload — file + provenance + analyst_notes → file_id |
| POST | `/analyze/{file_id}` | JWT | Run 3-model ensemble → analysis_id + scores + verdict |
| POST | `/deepdive/{analysis_id}` | JWT | Run static analysis tools + LLM synthesis (subprocess-isolated) |
| GET | `/analysis/{id}` | JWT | Get analysis + file + any deep dives |
| GET | `/reports?page=N&per_page=15&verdict=malicious|benign` | JWT | Paginated list |
| GET | `/reports/week` | JWT | Last 7 days of analyses |
| GET | `/findings` | JWT | Aggregated stats (total, malicious_rate, benign, deep_dives_count, week_total, avg_confidence) |
| GET | `/visualization/{sha256}` | JWT | The binary's grayscale PNG visualization |

### Frontend pages
| Route | Purpose |
|---|---|
| `/login` | Two-step MFA login page (credentials → TOTP) — Microsoft-style |
| `/` | Dashboard — 4 stat cards, verdict pie chart, recent confidence bar chart, recent analyses table |
| `/upload` | Drag-drop or click-to-browse, metadata fields (provenance + analyst notes), 3-step state machine (upload → analyzing → result) |
| `/analysis/:id` | Detailed view — verdict badge, per-model bar charts, binary visualization PNG, deep dive results (YARA matches, suspicious strings, entropy, agent summary, impact assessment) |
| `/reports` | Paginated history with verdict filter; mobile-responsive card list, desktop table |

Design system: IndiGO-inspired dark theme. Background `#020817`, indigo→fuchsia gradient accents, glassmorphism cards (`rgba(15,23,42,0.55)` + `backdrop-filter: blur(12px)`), Poppins font, Lucide icons. Fully responsive (mobile drawer with hamburger on screens < 768px).

### Telegram bot
- Commands: `/start`, `/recent` (last 5), `/week` (this week summary), `/findings` (full stats), `/status` (system health)
- Natural language: any other text is sent to Ollama with current backend stats as context; bot replies in user's language (es/en)
- Automated notifications: when `/api/analyze` or `/api/deepdive` completes, backend posts a Telegram message with the verdict + the visualization PNG attached
- Auth: bot uses its own admin credentials + TOTP secret to obtain a JWT for calling protected endpoints
- Graceful fallback when Ollama is unreachable: keyword-based keyword routing for common patterns

### Deep dive agent
- Subprocess-isolated from Flask workers (heavy imports stay in a separate process)
- Tools: `binary_strings.py` (printable strings extraction with heuristics for URLs, IPs, registry keys), `file_info.py` (magic-based file type, SHA-256, MD5, entropy), `yara_scan.py` (custom heuristic rules — Mimikatz strings, packer signatures, encrypted strings, exfil patterns), `disassemble.py` (planned, capstone-based)
- Orchestration: agent gathers all tool outputs, formats them, sends them to Ollama (llama3.2:3b) with a system prompt asking for a concise executive summary + impact assessment
- If LLM unavailable: returns the static analysis output verbatim with `agent_summary = "LLM unavailable. Static analysis results available above."`

### Authentication flow (be precise about this in the relevant sections)

```
1. POST /api/auth/credentials  {username, password}
   → 200 {pre_auth_token, username}   # JWT with scope=pre_auth, 5 min TTL
   → 401 {error}                       # invalid creds

2. POST /api/auth/totp  {pre_auth_token, totp_code}
   → 200 {token, user}                 # JWT with scope=full, 12h TTL
   → 401 {error}                       # invalid/expired pre_auth or wrong TOTP

3. All subsequent requests:
   Authorization: Bearer <full-jwt>
```

The `login_required` decorator rejects tokens with `scope=pre_auth`, so a leaked pre-auth token cannot access protected endpoints.

### Deployment (Azure Container Apps)
| Resource | Purpose | Region |
|---|---|---|
| Resource group `reconware-rg` | Group everything | — |
| ACR `reconwareacr2026` (Basic) | Docker images | East US |
| Container Apps Environment `reconware-env` | ACA env (Log Analytics workspace auto-created) | West US 2 |
| Container App `reconware-backend` | 1 CPU / 2 GiB, min=1 max=2, public ingress port 5000 | West US 2 |
| Container App `reconware-frontend` | 0.25 CPU / 0.5 GiB, min=0 max=1, public ingress port 80 | West US 2 |
| Container App `reconware-bot` | 0.5 CPU / 1 GiB, min=1 max=1, no ingress (Telegram polls) | West US 2 |
| PostgreSQL Flexible Server `reconware-pg-2026` | Burstable B1ms, PG 16, 32 GB | North Europe |
| Storage Account `reconwarestorage26` (Standard LRS) | Blob container `binaries` | West US 2 |

Why not all in one region: the Azure subscription (free Pay-as-you-go tier) blocked Container App Environments in East US ("MaxNumberOfEnvironmentsInSubExceeded") and PostgreSQL Flexible Server in East US / West US 2 ("location restricted"), so the only feasible regions were West US 2 for ACA and North Europe for PostgreSQL.

Why builds happen locally (not on ACR): the subscription returned `TasksOperationsNotAllowed` for ACR Build Tasks, so the deployment script builds the linux/amd64 image locally with Docker Buildx and then `docker push`es to ACR.

Why the frontend nginx config is special: when the proxied backend hostname is supplied via a variable, nginx does not auto-rewrite the upstream URI — we must use `proxy_pass https://$backend$request_uri;` (not `…/api/;`) or Flask receives just `/api/` and returns 404.

Why the deep dive runs as a subprocess: TensorFlow/Capstone/Ollama imports are heavy; isolating them keeps the Flask worker memory profile flat.

### Limitations and design decisions (explicit, document these honestly)
- **No GPU in Azure** — TensorFlow inference is CPU-only (still <2 s per binary because images are small)
- **No Ollama in Azure by default** — too costly for the project budget; deep dive shows graceful fallback
- **Mobile app skipped** — explicit scope reduction agreed with the instructor (responsive web instead)
- **IoT skipped** — explicit scope reduction
- **Telegram bot uses long polling, not webhooks** — simpler; rolling deploys briefly cause a `getUpdates` conflict, mitigated by an explicit lock-steal call at startup (`deleteWebhook` + `getUpdates?offset=-1&timeout=0`) and `drop_pending_updates=True` in `run_polling`
- **No CI/CD** — manual `./azure/redeploy.sh {frontend|backend|bot|all}` script with auto-incrementing image tags; CI/CD via GitHub Actions documented as future work

### Repository structure (use this for the class/architecture sections)

```
ai-reconware-daemon/
├── ml/
│   ├── train.py            # trains 3 models, saves .keras + metrics CSVs
│   ├── inference.py        # loads models, runs ensemble — used as a library
│   ├── dataset.py          # MalDeb loading, 70-15-15 split, binary_to_image()
│   ├── metrics.py          # evaluation helpers
│   ├── models/             # .keras + .h5 model files (gitignored)
│   └── results/            # plots, CMs, CSVs (gitignored)
├── backend/
│   ├── app.py              # Flask app factory + blueprint registration
│   ├── config.py           # env-driven config
│   ├── extensions.py       # db, migrate, cors
│   ├── auth.py             # JWT helpers + login_required decorator
│   ├── routes/             # files, analysis, reports, health, auth
│   ├── models/             # SQLAlchemy: BinaryFile, Analysis, DeepDive, User
│   ├── services/           # ml_service, agent_service, blob_service, telegram_service
│   └── migrations/         # Alembic
├── agent/
│   ├── agent.py            # subprocess entrypoint, gathers tools + calls LLM
│   ├── tools/              # binary_strings, file_info, yara_scan
│   └── prompts/system_prompt.txt
├── telegram_bot/
│   └── bot.py              # python-telegram-bot, lock-steal + handlers
├── frontend/
│   ├── src/
│   │   ├── App.tsx         # router, protected layout, mobile drawer
│   │   ├── components/Sidebar.tsx
│   │   ├── pages/{Login,Dashboard,Upload,Analysis,Reports}.tsx
│   │   └── lib/api.ts      # axios client + JWT interceptors
│   ├── Dockerfile.azure
│   ├── nginx.azure.conf
│   └── tailwind.config.js
├── docker/
│   ├── Dockerfile.backend
│   └── docker-compose.yml
├── azure/
│   ├── deploy.sh           # full one-shot deploy
│   └── redeploy.sh         # incremental redeploy with auto-tag versioning
├── create_user.py          # admin user + TOTP QR generation script
└── requirements-prod.txt
```

---

## Section-by-section guidance

Write each of these 15 sections (use the exact H2 titles below). For each I list what to cover and how deep. Use diagrams (mermaid) and tables where they add value. Do not invent metrics or features not listed in the background above.

### 1. Introduction
What ReconWare is, who built it (single developer, AI course capstone), why it matters, the high-level deliverable summary. 1–2 paragraphs framing the rest of the document. End with a "Scope" subsection that lists what was in scope (web platform, ML, agent, bot, Azure deployment) and what was deliberately out of scope (native mobile app, IoT, GPU inference, CI/CD automation).

### 2. Problem Statement
The malware analysis pain points: volume of new samples exceeds human capacity; signature-based AV misses novel variants; static reverse engineering requires expert tooling and time; analysts juggle multiple tools (PE-Bear, IDA, YARA, sandboxes); reporting back to a team is manual. Justify why an ML-first triage layer + AI agent is a valuable productivity tool, not a replacement for analysts. Cite the gap that motivates the work.

### 3. Objectives
A short paragraph + a bulleted list. General objective: deliver an end-to-end web platform that automates the first 80% of binary triage with ML and exposes deep-dive evidence + AI synthesis to analysts. Specific objectives: (a) train and compare ≥3 CNN architectures on MalDeb; (b) expose inference via REST API with persistent storage; (c) build a static-analysis agent that summarises findings via a local LLM; (d) build a responsive web UI; (e) integrate Telegram for notifications and conversational queries; (f) deploy the platform to Azure with documented IaC-style scripts.

### 4. State of the Art — Background and Prior Work
Cover, with brief citations/credit:
- **Binary visualization for malware detection** — Nataraj et al. (2011) "Malware Images: Visualization and Automatic Classification". Reference how converting bytes to grayscale pixels exposes structural patterns CNNs can learn.
- **CNN-based malware classification** — overview of CNNs from scratch vs transfer learning (ResNet, EfficientNet)
- **Transfer learning for security tasks** — pretrained ImageNet features generalize because byte-image patterns share low-level structure (edges, gradients)
- **YARA rule engines** — pattern matching as a static-analysis primitive; explain the custom heuristic rules used here (not a full YARA implementation)
- **LLM agents in security** — recent trend of using LLMs to summarize static-analysis findings (e.g., Mandiant LLM-assisted triage); position llama3.2:3b as a lightweight, on-prem, privacy-preserving option
- **MalDeb dataset** — credit Septiyani, Khairul, Prastiyo (Institut Teknologi Bandung); explain why a balanced PE-only dataset is a good academic baseline but limited for real-world (no installers, no Mach-O/ELF)
- **TOTP-based MFA** — RFC 6238 reference; why 2FA matters when an analyst console can trigger expensive AI workflows

### 5. Requirements
Two tables:

**Functional requirements** (FR-01 … FR-NN), categorized by module (Auth, Upload, ML, Deep Dive, Reporting, Notifications, Bot). Examples:
- FR-01 The system shall require username + password followed by a TOTP code from a TOTP-compatible authenticator app before allowing access to any protected resource.
- FR-02 The system shall accept binary files up to 50 MB via multipart upload and persist them to object storage keyed by SHA-256.
- FR-03 …

**Non-functional requirements** (NFR-01 … NFR-NN): security (bcrypt, JWT, HTTPS-only ingress), performance (inference < 2 s per file), scalability (Container Apps auto-scaling 0–2 backend replicas), availability (Azure SLA), usability (responsive UI, dark theme, ≤3 clicks from login to verdict), maintainability (modular blueprints, separation of training/inference scripts), portability (Docker-based).

### 6. Use Cases / User Stories
A small set of user stories in the "As a … I want … so that …" format (analyst stories + admin stories + bot user stories). Then an enumerated list of formal use cases (UC-01 Submit binary for analysis, UC-02 Authenticate with MFA, UC-03 Run deep dive, UC-04 Query stats via Telegram, etc.). For 3–4 of the most important use cases, give a structured description (Actor / Preconditions / Main flow / Alternative flows / Postconditions).

### 7. Use Case Diagrams
Provide one or two **mermaid** diagrams. Mermaid does not have a native UML use-case syntax, so use `graph TD` with subgraphs to represent actor → use-case relationships. Example structure:

```mermaid
graph LR
    Analyst(("👤 Analyst"))
    BotUser(("📱 Bot User"))
    Admin(("🛠 Admin"))
    subgraph ReconWare System
        UC1[Authenticate MFA]
        UC2[Upload Binary]
        UC3[Run ML Classification]
        UC4[Run Deep Dive]
        UC5[Review Analysis]
        UC6[Browse Reports]
        UC7[Query via Telegram]
        UC8[Receive Notifications]
        UC9[Manage Users]
    end
    Analyst --> UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC8
    BotUser --> UC7 & UC8
    Admin --> UC9
```

Add a short legend underneath explaining each use case.

### 8. Data Dictionary and Entity-Relationship Model
A **data dictionary** as a table per entity with columns: field name, data type, constraints (PK/FK/UNIQUE/NOT NULL), description, example value. Cover all four tables (`binary_files`, `analyses`, `deep_dives`, `users`).

Then an **ER diagram** in mermaid:

```mermaid
erDiagram
    BINARY_FILES ||--o{ ANALYSES : "has"
    ANALYSES ||--o{ DEEP_DIVES : "has"
    USERS ||..|| ANALYSES : "(audit, future)"
    BINARY_FILES {
        uuid id PK
        varchar filename
        varchar sha256 UK
        bigint file_size
        text blob_url
        text provenance
        text analyst_notes
        timestamp submitted_at
    }
    ANALYSES {
        uuid id PK
        uuid file_id FK
        varchar verdict
        float confidence
        float ensemble_score
        jsonb model_scores
        timestamp created_at
    }
    DEEP_DIVES {
        uuid id PK
        uuid analysis_id FK
        jsonb strings_found
        jsonb yara_matches
        float entropy
        varchar file_type
        text agent_summary
        text impact_assessment
        timestamp created_at
    }
    USERS {
        uuid id PK
        varchar username UK
        varchar password_hash
        varchar totp_secret
        timestamp created_at
    }
```

### 9. Class Diagrams
Cover the backend and ML layers. One mermaid class diagram showing the SQLAlchemy models + their relationships, and a second one showing the service layer (`MLService`, `AgentService`, `BlobService`, `TelegramService`) plus how they interact with the routes blueprint. A third small one for the ML inference module showing `load_model`, `predict_from_image_array`, `predict_binary`, `binary_to_image`.

Use mermaid `classDiagram` syntax. Show relevant attributes and key methods (not every getter). Keep each diagram focused — don't dump everything in one giant graph.

### 10. GUI Design / Mockups
Since we don't have Figma exports, describe each page in prose + a small ASCII or mermaid wireframe per page. For each: purpose, layout, primary action, visual style choices (dark theme, glassmorphism, gradient accents). Include screenshots if you can reference paths (`docs/screenshots/dashboard.png` etc.) but if not, the wireframes + descriptions are sufficient. Cover all 5 pages (Login, Dashboard, Upload, Analysis, Reports) plus the mobile drawer behavior.

Include the design system summary: colors (`#020817` background, indigo-500 `#6366f1`, fuchsia-500 `#d946ef`, emerald-400 for benign, red-400 for malicious), typography (Poppins for UI, JetBrains Mono for code/hashes), spacing scale (Tailwind defaults), component primitives (`.card`, `.btn-primary`, `.btn-ghost`, `.input`, `.badge-malicious`, `.badge-benign`).

### 11. Web Services Catalog and API Documentation
For each REST endpoint listed in the API table above, provide:
- HTTP method + path
- Auth requirement
- Request body schema (or query/path params)
- Response schema with one example response (200 and one error)
- Sample `curl` invocation

Group by blueprint (Auth, Files, Analysis, Reports, Health). For the auth endpoints, include both steps with example tokens (use placeholder strings, never real ones).

### 12. Tests (Unit, Functional, Integration)
Three subsections:

**Unit tests** — list the unit-testable surfaces and give example test cases:
- `ml.dataset.binary_to_image` — byte stream of known content produces deterministic image
- `backend.auth.create_token` / `decode_token` — roundtrip with various scopes
- `backend.models.user.User.set_password` / `check_password` — bcrypt round-trip
- `backend.models.user.User.verify_totp` — given a fixed secret, the current TOTP verifies, an old one rejected
- `backend.services.blob_service.upload_binary` / `download_binary` — local fallback path

**Functional tests** — black-box scenarios:
- FT-01 Auth flow: credentials → pre_auth → totp → JWT → /api/me returns user
- FT-02 Pre-auth scope cannot call protected endpoints
- FT-03 Upload + analyze: a known malicious sample receives verdict=malicious with confidence > 0.5
- FT-04 Deep dive on a sample with known suspicious strings surfaces them
- FT-05 Reports pagination + verdict filter
- FT-06 Telegram notification fires on analyze + on deep dive

**Integration tests** — end-to-end across services:
- IT-01 Upload via frontend nginx proxy → backend → blob → ML inference → DB persistence → Telegram notification arrives
- IT-02 Bot conversational query — `/findings` returns current DB stats; "tell me about the last scan" returns the most recent verdict
- IT-03 Auth flow through nginx proxy works with HTTPS upstream + Host header rewriting

For each test category, recommend tools (pytest + pytest-flask for unit/functional; Postman/Newman or hurl for API black-box; manual checklist for the Telegram integration since it depends on a real bot).

### 13. Architecture Diagram of the Proposed Model
One large mermaid diagram showing the deployed Azure architecture: the user (browser + Telegram client), the three Container Apps (frontend nginx, backend Flask/Gunicorn, bot polling worker), the supporting Azure resources (PostgreSQL Flexible Server in North Europe, Blob Storage, ACR, Container Apps Environment + Log Analytics), and the data flow arrows (upload → blob → inference → DB → notification → user). Add a second, smaller diagram showing the ML training pipeline (MalDeb → preprocessing → 3 model trainers → saved .keras files → inference module used by backend).

Suggested format:

```mermaid
graph TB
    subgraph Users
        Browser[Web Browser]
        Telegram[Telegram Client]
    end
    subgraph "Azure West US 2"
        subgraph "Container Apps Env"
            FE[reconware-frontend<br/>nginx + React build]
            BE[reconware-backend<br/>Flask + Gunicorn + 3 ML models]
            Bot[reconware-bot<br/>python-telegram-bot polling]
        end
        Blob[(Azure Blob<br/>binaries container)]
        ACR[(Azure Container<br/>Registry)]
    end
    subgraph "Azure North Europe"
        PG[(PostgreSQL 16<br/>Flexible Server)]
    end
    TG[Telegram Bot API]
    Browser -- HTTPS --> FE
    FE -- proxy /api/ --> BE
    BE --> PG
    BE --> Blob
    BE -- sendPhoto --> TG
    Bot -- getUpdates --> TG
    Bot -- HTTPS API --> BE
    TG --> Telegram
    ACR -. pull image .-> FE
    ACR -. pull image .-> BE
    ACR -. pull image .-> Bot
```

### 14. Results and Discussion
**Quantitative results**:
- Per-model test metrics (accuracy, precision, recall, F1, AUC-ROC) — fill in the table from the background; if you don't have precise precision/recall numbers, state "see `ml/results/metrics.csv`" and explain how the ensemble outperforms individual models on borderline samples
- Confusion matrix description for each model
- Inference latency: ~1.5–2 s per binary on the deployed Container App (CPU-only, 1 vCPU / 2 GiB)
- Deployment cold-start: ~10 s for the backend (TensorFlow import dominates)

**Qualitative discussion**:
- Strengths: high accuracy on the in-distribution test set; ensemble provides resilience against single-model failure; transfer-learning models converged in fewer epochs than CustomCNN but CustomCNN ended up most accurate (interesting result — likely because byte-image patterns differ from natural images more than expected)
- Weaknesses and limitations: dataset is **PE-only** (won't generalize); installers (NSIS, InnoSetup) trigger false positives because the benign training set lacks them; no obfuscation/packing detection beyond entropy; LLM agent summary unavailable in Azure deployment (cost trade-off, graceful fallback)
- Operational findings discovered during deployment: Azure free-tier subscriptions block several common regions for PostgreSQL Flexible Server and Container Apps Environments; ACR Build Tasks are not available on the free tier, forcing local Docker builds and pushes; nginx's `proxy_pass` with a hostname variable does NOT auto-rewrite the URI (cost us 30 min of debugging — document this gotcha); python-telegram-bot's long polling does not survive rolling container redeploys cleanly without an explicit lock-steal call at startup

### 15. Recommendations and Future Work
- **Dataset expansion** — add ELF, Mach-O, installers, packed/obfuscated samples; periodically retrain on Malware Bazaar
- **Adversarial robustness testing** — evasion via byte-padding, section insertion
- **Production LLM agent** — deploy Ollama on a GPU-backed Azure VM or switch to a hosted API for synthesis; experiment with larger models (llama3.2:11b)
- **MITRE ATT&CK mapping** — agent tags deep-dive findings with technique IDs
- **Real YARA engine integration** — replace heuristic rules with a curated YARA ruleset (e.g., Florian Roth's signature-base)
- **Webhook-based Telegram bot** — eliminate the long-polling conflict on redeploys
- **CI/CD with GitHub Actions** — `git push` to main → build on GitHub runners (free x86) → push to ACR → ACA update; eliminates the slow local cross-compile
- **Role-based access control** — currently single admin user; multi-tenant with per-analyst access logs
- **Sandbox integration** — couple the static analysis with a dynamic-analysis sandbox (Cuckoo, CAPE) for behavioral indicators
- **Cost / sustainability** — currently ~$15–25/mo with min-replicas=0 on frontend; scale-to-zero on backend would lose warm models; explore Azure Functions for the inference path

---

## Final instructions to the writing model

1. Produce one Markdown file ready to commit to `docs/ReconWare-Documentation.md`.
2. English throughout. Academic but readable. Avoid marketing fluff.
3. Use the exact technical facts above. Do not invent metrics, libraries, or features.
4. Where the background says "explicit limitation", document it honestly — graders reward self-awareness.
5. Diagrams in **mermaid** code blocks. Tables in standard Markdown. Code samples in fenced blocks with language identifiers.
6. Cross-link sections where useful ("see §11 for the full endpoint reference").
7. Open with a one-paragraph executive summary above the table of contents, and include a Markdown table of contents.
8. Close with a short References section listing the works credited (Nataraj 2011, MalDeb authors, RFC 6238, the relevant framework docs).
