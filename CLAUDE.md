# ReconWare — AI Malware Analysis Platform
## CLAUDE.md — Project Context & Rubric Tracker

**Deadline:** ~5 days from 2026-05-22 | **Solo developer** | **Azure $200 credits**

---

## Quick Status Board

| Component | Status | Notes |
|---|---|---|
| ML Training Pipeline | ✅ DONE | CNN 96%, ResNet 91%, EfficientNet 94.5% |
| ML Inference Script | ✅ DONE | Separate from training, .keras format |
| Flask Backend API | ✅ CODE | Flask + SQLAlchemy + PostgreSQL — needs DB setup |
| AI Agent (Deep Dive) | ✅ CODE | Ollama + tools — needs Ollama pull |
| Telegram Bot | ✅ CODE | python-telegram-bot — needs bot token |
| React Frontend | ✅ CODE | Dark dashboard running locally |
| Azure Deployment | ⬜ TODO | Container Apps + Azure DB for PostgreSQL |
| Documentation | ⬜ TODO | English, all sections |

---

## Rubric Checklist

### 1. Presentation in English (10%)
- [ ] Slides deck (prepared last)

### 2. Documentation in English (40%)
- [ ] Introduction
- [ ] Problem statement
- [ ] Objectives
- [ ] State of the Art / Background / Prior Work
- [ ] Requirements
- [ ] Use Cases / User Stories
- [ ] Use Case Diagrams
- [ ] Data Dictionary & ER Diagram
- [ ] Class Diagrams
- [ ] GUI Design / Mockups
- [ ] Web Services Catalog & API Documentation
- [ ] Tests (Unit, Functional, Integration)
- [ ] Architecture diagram of proposed model
- [ ] Results & Discussion
- [ ] Recommendations & Future Work

### 3. AI Model (5%)
- [x] Binary visualization classification (MalDeb dataset)
- [x] Classes: Benign vs Malicious
- [x] Min 3 models trained and compared

### 4. ML Best Practices (10%)
- [x] 70-15-15 train/val/test split (14593 / 3127 / 3128 — stratified)
- [x] Class balancing addressed (dataset is balanced 10,424/10,424 — documented + augmentation applied)
- [x] Minimum 3 models: CustomCNN (96.0%), ResNet50 (90.9%), EfficientNetB0 (94.5%)
- [x] Metrics: Accuracy, Precision, Recall, F1, AUC-ROC, Confusion Matrix
- [x] Model serialization (save as .keras native format)
- [x] Separate training script (`ml/train.py`) from inference (`ml/inference.py`)
- [x] Python + TensorFlow/Keras

### 5. Backend (10%)
- [ ] Flask REST API
- [ ] File upload endpoint (binary → converted to image → inference)
- [ ] Analysis CRUD endpoints
- [ ] PostgreSQL database (Azure)
- [ ] SQLAlchemy ORM

### 6. Frontend (10%)
- [ ] React (web responsive)
- [ ] Dark minimalist dashboard
- [ ] Upload form with metadata fields
- [ ] Diagnosis results view
- [ ] History / diagnostics list
- [ ] Deep-dive analysis trigger

### 7. Cloud Deployment (5%)
- [ ] Dockerized services
- [ ] Azure Container Apps (backend + frontend)
- [ ] Azure Database for PostgreSQL Flexible Server
- [ ] Azure Blob Storage (uploaded binaries)

### 8. IoT (10%) — **SKIPPED** (agreed with student)

---

## Architecture Overview

```
User (Browser / Telegram)
        │
        ▼
┌─────────────────────────────────────────────────────┐
│                  React Frontend                      │
│  Upload → Metadata form → Diagnosis → Deep Dive     │
└──────────────────┬──────────────────────────────────┘
                   │ REST API (JSON)
                   ▼
┌─────────────────────────────────────────────────────┐
│                Flask Backend                         │
│  /api/upload  /api/analyze  /api/deepdive            │
│  /api/reports /api/findings                          │
│                                                      │
│  ┌─────────────────┐  ┌──────────────────────────┐  │
│  │  ML Service     │  │  Agent Service            │  │
│  │  (3 models)     │  │  (Ollama + Tools)         │  │
│  └─────────────────┘  └──────────────────────────┘  │
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │  PostgreSQL (Azure)  +  Azure Blob Storage   │   │
│  └──────────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
        ┌──────────────────┐
        │  Telegram Bot     │
        │  Notifications   │
        │  Query interface │
        └──────────────────┘
```

---

## Tech Stack

| Layer | Tech |
|---|---|
| ML | Python 3.11, TensorFlow 2.x, Keras, scikit-learn, NumPy, Pillow |
| Backend | Python 3.11, Flask 3.x, SQLAlchemy, psycopg2, python-multipart |
| Agent | Ollama (llama3.2), LangChain, python-magic, capstone, r2pipe |
| Bot | python-telegram-bot 20.x |
| Frontend | React 18, TypeScript, TailwindCSS, Recharts, Axios |
| DB | PostgreSQL 16 (Azure Flexible Server) |
| Storage | Azure Blob Storage |
| Deploy | Docker, Azure Container Apps |

---

## Dataset

- **Name:** MalDeb Dataset (IEEE DataPort)
- **Location:** `maldeb-dataset/` (local)
- **Classes:** `Benign/` (10,424 images) | `Malicious/` (10,424 images)
- **Format:** PNG — Windows PE binaries visualized as grayscale images (Nataraj, 2011)
- **Balance:** Perfectly balanced — no resampling needed, but use augmentation + document it
- **Split:** 70% train / 15% val / 15% test → stratified

### Dataset Provenance
- **Malicious sources:** Malware-Repo, TheZoo, Malware Bazaar, Malware Database, TekDefense
- **Benign sources:** Windows 10/11 system applications + open-source repos (SourceForge, PortableFreeware, CNET, FileForum)
- **Validation:** All samples scanned via VirusTotal
- **Technique:** Binary → grayscale image per Nataraj (2011) — https://vision.ece.ucsb.edu/research/signal-processing-malware-analysis
- **Collectors:** Debi Amalia Septiyani & Halimul Hakim Khairul (Institut Teknologi Bandung, 2022); Dani Agung Prastiyo (ITB, 2023)
- **Scope:** Windows PE executables only — model will not generalize to ELF/Mach-O/installers
- **Known limitation:** Benign set = small uncompressed PE; compressed installers (NSIS/InnoSetup) produce false positives

---

## Project File Structure

```
ai-reconware-daemon/
├── maldeb-dataset/           # Source dataset
│   ├── Benign/               # 10,424 PNG images
│   └── Malicious/            # 10,424 PNG images
│
├── ml/                       # Part 1: CV/AI Models
│   ├── train.py              # Training script (CNN, ResNet50, EfficientNetB0)
│   ├── inference.py          # Inference-only script (loads saved models)
│   ├── dataset.py            # Data loading, split, augmentation
│   ├── metrics.py            # Evaluation helpers
│   ├── models/               # Saved .h5 files + metadata JSON
│   └── results/              # Plots, confusion matrices, metrics CSVs
│
├── backend/                  # Part 2 + 5: Flask API
│   ├── app.py                # App factory
│   ├── config.py             # Config from env vars
│   ├── extensions.py         # db, migrate init
│   ├── routes/
│   │   ├── analysis.py       # POST /api/analyze, GET /api/analysis/{id}
│   │   ├── files.py          # POST /api/upload
│   │   ├── reports.py        # GET /api/reports, /api/findings
│   │   └── health.py         # GET /api/health
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── analysis.py
│   │   ├── binary_file.py
│   │   └── deep_dive.py
│   ├── services/
│   │   ├── ml_service.py     # Load models, run inference
│   │   ├── agent_service.py  # Trigger deep dive agent
│   │   ├── blob_service.py   # Azure Blob upload/download
│   │   └── telegram_service.py
│   └── migrations/
│
├── agent/                    # Part 2: AI Agent (deep dive)
│   ├── agent.py              # LangChain agent entrypoint
│   ├── tools/
│   │   ├── binary_strings.py # Extract printable strings
│   │   ├── file_info.py      # file type, hashes, entropy
│   │   ├── disassemble.py    # capstone disassembly snippets
│   │   └── yara_scan.py      # YARA rule matching
│   └── prompts/
│       └── system_prompt.txt
│
├── telegram_bot/
│   └── bot.py                # Webhook handler + command routing
│
├── frontend/                 # Part 6: React
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Upload.tsx
│   │   │   ├── Analysis.tsx
│   │   │   └── Reports.tsx
│   │   ├── components/
│   │   └── App.tsx
│   └── package.json
│
├── docker/
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
│
├── azure/
│   └── azure-deploy.sh       # ACA deployment script
│
├── docs/                     # Documentation (English)
│   └── architecture.md
│
├── requirements.txt          # Backend + ML deps
├── .env.example
├── CLAUDE.md                 # This file
└── README.md
```

---

## Key Decisions & Constraints

1. **Mobile skipped** — rubric items 6 (mobile) and 8 (IoT) deprioritized; focus on responsive web
2. **Ollama local agent** — use llama3.2:3b for fast inference; no external LLM API cost
3. **Azure budget** — use Flexible Server (Burstable B1ms, $13/mo) + Container Apps (consumption plan) + Blob Storage Standard LRS
4. **Binary → image conversion** — upload binary file, backend converts it to grayscale PNG using byte-to-pixel, then feeds to model
5. **Three models** — CustomCNN (from scratch), ResNet50 (pretrained ImageNet), EfficientNetB0 (pretrained) — ensemble final vote
6. **Separate train/inference** — `ml/train.py` trains and saves; `ml/inference.py` loads and predicts; backend calls `inference.py` logic via `ml_service.py`

---

## Day-by-Day Plan

| Day | Focus | Deliverables |
|---|---|---|
| Day 1 (May 22-23) | ML Pipeline | `ml/train.py`, `ml/inference.py`, `ml/dataset.py`, 3 saved models, metrics |
| Day 2 (May 23-24) | Backend API | Flask app, DB schema, upload+analyze endpoints, ml_service |
| Day 3 (May 24-25) | Agent + Telegram | LangChain agent with tools, Telegram bot notifications + queries |
| Day 4 (May 25-26) | Frontend | React dashboard, upload form, results, dark theme |
| Day 5 (May 26-27) | Deploy + Docs | Docker, Azure, documentation, README, architecture diagrams |

---

## API Endpoints Summary

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/upload` | Upload binary file + metadata |
| POST | `/api/analyze/{file_id}` | Run ML classification on uploaded file |
| POST | `/api/deepdive/{analysis_id}` | Trigger agent deep dive |
| GET | `/api/analysis/{id}` | Get analysis result |
| GET | `/api/reports` | List all analyses (filterable by date) |
| GET | `/api/findings` | Aggregated findings/stats |
| GET | `/api/health` | Health check |

---

## Database Schema (PostgreSQL)

### `binary_files`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| filename | VARCHAR | Original filename |
| sha256 | VARCHAR(64) | File hash |
| file_size | BIGINT | Bytes |
| blob_url | TEXT | Azure Blob URL |
| provenance | TEXT | Analyst-provided source info |
| analyst_notes | TEXT | |
| submitted_at | TIMESTAMP | |

### `analyses`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| file_id | UUID FK | → binary_files |
| verdict | VARCHAR | 'malicious' or 'benign' |
| confidence | FLOAT | 0-1 |
| cnn_score | FLOAT | Per-model score |
| resnet_score | FLOAT | |
| efficientnet_score | FLOAT | |
| created_at | TIMESTAMP | |

### `deep_dives`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| analysis_id | UUID FK | → analyses |
| strings_found | JSONB | Notable strings |
| yara_matches | JSONB | Matched rules |
| entropy | FLOAT | File entropy |
| file_type | VARCHAR | |
| agent_summary | TEXT | LLM-generated summary |
| impact_assessment | TEXT | |
| created_at | TIMESTAMP | |

---

## Telegram Bot Commands

| Command | Description |
|---|---|
| `/start` | Welcome + help |
| `/recent` | Last 5 analyses |
| `/week` | This week's summary |
| `/findings` | Aggregated stats |
| `/status` | System health |
| `/ask <question>` | Free-form query to agent |

---

## When Asking Claude About This Project

Reference this file with: "check CLAUDE.md for project context"
- The rubric checklist tracks what's done vs pending
- The day-by-day plan shows current phase
- Update the Status Board as items complete
