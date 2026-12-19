# AICTE VerifyAI

> **Smart India Hackathon (SIH 2026) | Problem Statement SIH26261**  
> **Automated Scrutiny & Cross-Document Verification Platform for AICTE Technical Institution Approvals**  
> *Grounded in AICTE Approval Process Handbook (APH 2024–2027) Statutory Norms*

---

## 📌 Executive Summary

Every academic year, thousands of technical institutions across India submit comprehensive approval dossiers to the **All India Council for Technical Education (AICTE)** seeking Extension of Approval (EoA), new program introductions, intake expansions, or campus variations. A single institutional filing regularly spans dozens of complex legal, administrative, and infrastructural instruments—including registered land deeds, encumbrance certificates, municipal land use NOCs, approved building plans, fire safety certificates, and faculty cadre registers.

Manual verification of these submissions presents severe systemic challenges:
- **High cognitive load and review delays:** Scrutiny committees must manually cross-check hundreds of tabular and textual data points across separate instruments.
- **Cross-document discrepancies:** Subtle mismatches in trust nomenclature, survey numbers, contiguous land area hectares vs. acres, built-up carpet areas, and validity dates frequently slip past manual inspection.
- **Data integrity and auditability:** Institutional scrutiny requires a strictly auditable, tamper-evident trail separating objective public registry data from applicant claims and official scrutiny decisions.

**AICTE VerifyAI** solves this challenge by delivering an **AI-powered, human-in-the-loop regulatory intelligence workspace**. The platform automates document intake, text/structural extraction, statutory rule validation, and cross-instrument reconciliation, while keeping final decisions firmly in the hands of authorized AICTE scrutiny officers with complete cryptographic audit logging.

---

## 🏛️ Regulatory Grounding: AICTE APH 2024–2027

The app cites clauses of the official **AICTE Approval Process Handbook (APH) 2024–2027** so a reviewer knows where to look. It does **not** enforce the handbook's numeric limits yet. This table separates what is automated from what the reviewer still checks:

| Clause | Automated today | Left to the reviewer |
|---|---|---|
| **§6.17 & Annexure 1 (land)** | Compares land area (acres, hectares, sq. m, gunthas, cents) and survey numbers between documents | Minimum acreage, continuous land, mortgages |
| **§6.14 (faculty)** | Checks that a faculty record was uploaded | 1:2:6 cadre ratio, student ratio, PhD subject |
| **§6.16 (fire and structure)** | Checks dates and expiry found in the text; asks for infrastructure evidence for new institutions | Seals, signatures, stability certificate details |
| **§6.19 & Annexure 4 (facilities)** | Checks that infrastructure evidence was uploaded | Carpet area, computer counts |

The document checklists (`backend/app/services/validation/checklists.py`) and most compliance rules (`backend/app/services/compliance/rules.py`) are labelled in the code as demonstration rules, not official AICTE requirements.

---

## ✨ Key Features & Implemented Capabilities

### 1. Multi-Stage Document Intake & Field Extraction
- **Native Vector PDF & OCR Pipeline:** Extracts text and metadata using high-precision native parsing (**PyMuPDF / Fitz**) with fallback to **Tesseract OCR** for scanned instruments.
- **Multi-File Reconciler:** Accepts uploads for Land Title Deeds, Land Use Certificates, Fire NOCs, Building Plans, and Faculty Rolls, performing automatic SHA-256 fingerprinting on intake.
- **Field Normalization:** Handles diverse date formats (DD/MM/YYYY, ISO, text), land measurement units (acres, square meters, hectares, cents, guntas), and trust naming variations.

### 2. Cross-Document Reconciliation Engine
- Automatically correlates field values across distinct uploaded instruments (e.g., matching the land parcel surveyed in the Title Deed against the parcel cited in the municipal Non-Encumbrance Certificate).
- Classifies comparison outcomes into four discrete states:
  - `MATCH`: Values align within statutory tolerance thresholds.
  - `MISMATCH`: Direct contradiction identified between institutional records.
  - `NEEDS_REVIEW`: Unreadable file, or values that cannot be converted to the same unit or date format.
  - `MISSING`: Required regulatory instrument or mandatory clause absent from the dossier.

### 3. Authorized Human-in-the-Loop Review Workspace
- **Zero Automated Sanctions:** AI suggestions highlight evidence and cite clauses; official decisions (*Verify Dossier*, *Request Clarification*, *Escalate to Regional Officer*, *Reject*) require reviewer authorization.
- **Institutional Scrutiny Dossier Modal:** Comprehensive scrutiny interface featuring Reference Provenance, Statutory Checkpoints, Reviewer Action Workbench, Case Notes, and Audit History.
- **Official Watermarked Dossier PDF Export:** Instant client-side generation of an official Institutional Verification Summary Report with AICTE Permanent ID, AISHE code, SHA-256 integrity hash, and regulatory watermark.

### 4. Dual-Dataset Architecture & Real/Synthetic Isolation
- **Dataset Isolation Policy:** To prevent false compliance claims, the system strictly separates synthetic demo submissions from authentic public reference data.
- **Synthetic Demo Dataset (30 Submissions):** Pre-seeded with realistic institutional profiles and 21 statutory findings for testing and committee demonstration.
- **Public Reference Directory (10 Premier HEIs):** Real, immutable institutional baseline records (PSG College of Technology, COEP Pune, Delhi Technological University, BMS College of Engineering, etc.) imported from official AICTE and AISHE public registries with authentic permanent IDs.
- **Universal Dataset Toggle:** Both Overview and Analytics pages feature independent **Synthetic Data / Real Data** toggles backed dynamically by SQLite.

### 5. Dynamic Evaluation Centre
- Benchmark that runs 24 labelled cases through the real document pipeline.
- Interactive confusion matrix supporting one-click cell filtering and detailed drill-down into contributing test case records.

### 6. Cherry Blossom Noir Design System
- Custom high-contrast executive dark UI engineered for prolonged reviewer focus.
- Palette: Plum Noir (`#351D31`), Cherry Blossom (`#8A2F5B`), Rose Vivid (`#C14E83`), Snow Pure (`#FFFAFC`).
- Accessible keyboard navigation, smooth sequential SVG chart animations, and responsive layouts.

---

## 🔄 End-to-End Scrutiny Workflow

```mermaid
flowchart TD
    A["Institutional Application Dossier\n(PDF / Scanned Documents)"] --> B["Intake & SHA-256 Hashing\n(Document Storage Engine)"]
    B --> C["Dual-Path Extraction\n(PyMuPDF Native + OCR Fallback)"]
    C --> D["Field Normalization &\nCross-Document Comparison Engine"]
    D --> E["Statutory Rules Validator\n(AICTE APH 2024-2027 Clauses)"]
    E --> F["Prioritized Review Queue\n(Risk Score, Severity, Flags)"]
    F --> G["Human Scrutiny Workspace\n(Reviewer Inspection & Evidence Matching)"]
    G --> H{"Reviewer Decision"}
    H -->|"Compliant"| I["Verify Dossier\n(Export Watermarked PDF)"]
    H -->|"Minor Issue"| J["Request Clarification\n(Notify Applicant)"]
    H -->|"Discrepancy"| K["Escalate to Regional Officer\n(Hearing Pipeline)"]
    H -->|"Violation"| L["Reject Application\n(Statutory Citing)"]
    I & J & K & L --> M["Immutable Audit Event Trail\n(SQLite + Actor Attribution)"]
```

---

## 📊 Evaluation Centre & Empirical Benchmark Results

The Evaluation Centre builds small PDF files for 24 labelled cases (`backend/data/benchmark_cases.json`), sends them through the same code an upload uses, and counts how often the app's answer matches the expected one. Nothing is stored in advance: changing the pipeline changes the score.

### Measured result (19 December 2026, PyMuPDF only, Tesseract not installed)

| Group | Correct | Scored | Not run |
|---|---|---|---|
| Clean PDFs | 2 | 6 | 0 |
| Land units | 5 | 6 | 0 |
| Differences between documents | 1 | 6 | 0 |
| Scanned pages | 1 | 1 | 5 (need Tesseract) |
| **Total** | **9 (47.4%)** | **19** | **5** |

- **No false alarms:** every problem it raised was real. But it missed 8 of 11 real problems.
- **Why it misses:** all 10 wrong answers are cases where the app has no check yet: intake, academic year, AISHE certificate, digital signature, split land, GPU count, mortgage, PhD subject, NBA certificate and trust name.
- **First run:** 8 of 19 (42.1%). It exposed a bug reading "10,000 sq. metres", which was then fixed.
- **Older figure:** earlier versions showed 87.5%. Those predicted answers were typed into the file by hand, so that number was not a measurement and has been removed.
- The documents are short and synthetic. This is not a claim about real applications.

Run it from the Evaluation Centre page, or:

```bash
cd backend
python -c "from app.services.evaluation_runner import run_benchmark_evaluation as run; print(run()['summary'])"
```

---

## 🛠️ Technology Stack

### Frontend Architecture
- **Framework:** [React 19.3](https://react.dev/) with [TypeScript 6.0](https://www.typescriptlang.org/)
- **Build Tool:** [Vite 8.3](https://vitejs.dev/) with Hot Module Replacement (HMR)
- **Styling:** [Tailwind CSS v4.3](https://tailwindcss.com/) with native CSS variables for Cherry Blossom Noir theme
- **Icons:** [Lucide React](https://lucide.dev/) (consistent UI glyphs)
- **Document Generation:** [jsPDF 4.2](https://parall.ax/products/jspdf) (client-side scrutiny report and watermark rendering)
- **Static Analysis:** [Oxlint 1.88](https://oxc.rs/) for high-speed AST verification

### Backend Architecture
- **Framework:** [FastAPI 0.104+](https://fastapi.tiangolo.com/) with [Pydantic v2](https://docs.pydantic.dev/) schemas
- **Server:** [Uvicorn 0.24+](https://www.uvicorn.org/) (ASGI high-concurrency server)
- **Database & ORM:** [SQLite 3](https://www.sqlite.org/) with [SQLAlchemy 2.0+](https://www.sqlalchemy.org/)
- **Document Extraction:** [PyMuPDF 1.23+ (Fitz)](https://pymupdf.readthedocs.io/) (vector text, layout analysis, PDF stream parsing)
- **OCR Engine:** [pytesseract 0.3+](https://github.com/madmaze/pytesseract) with [Pillow 10.0+](https://python-pillow.org/)
- **Authentication:** Google OAuth 2.0 / OpenID Connect with [google-auth 2.0+](https://github.com/googleapis/google-auth-library-python) and role allowlist gating
- **Testing:** [pytest 8.4+](https://docs.pytest.org/) and [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio)

---

## 📂 Project Directory Structure

```text
AICTE-VerifyAI/
├── .env.example               # Root environment configuration template
├── package.json               # Frontend dependencies, build & lint scripts
├── vite.config.ts             # Vite configuration with React & Tailwind plugins
├── tsconfig.json              # TypeScript project references
├── index.html                 # Single-page application root
│
├── backend/                   # Python FastAPI Backend
│   ├── .env.example           # Backend environment configuration template
│   ├── requirements.txt       # Production & test Python dependencies
│   ├── verifyai.db            # Local SQLite database (git-ignored)
│   ├── app/
│   │   ├── main.py            # FastAPI entry point, middleware, lifecycle events
│   │   ├── database.py        # SQLAlchemy engine, session factories, declarative base
│   │   ├── config.py          # Pydantic Settings configuration parser
│   │   ├── models.py          # SQLAlchemy models (Applications, Documents, Audit, etc.)
│   │   ├── schemas.py         # Pydantic validation schemas & DTOs
│   │   ├── routes/            # REST API endpoints
│   │   │   ├── applications.py   # Application CRUD, uploads, cross-doc checks
│   │   │   ├── audit.py          # Audit event querying and trail streaming
│   │   │   ├── auth.py           # Reviewer login, Google OAuth, token management
│   │   │   ├── compliance.py     # Rule evaluations and statutory findings
│   │   │   ├── dashboard.py      # Aggregate KPIs and activity feeds (mode-isolated)
│   │   │   ├── documents.py      # Document viewing and metadata retrieval
│   │   │   ├── evaluation.py     # Evaluation Centre trigger & matrix queries
│   │   │   ├── health.py         # System health, OCR engine & storage status
│   │   │   ├── reference_data.py # Public HEI directory, dossier workspace, actions
│   │   │   └── reviewer.py       # Reviewer action queue & case assignment
│   │   └── services/          # Core Business Logic & Algorithms
│   │       ├── cross_doc_engine.py    # Inter-instrument consistency engine
│   │       ├── dataset_importer.py    # Official AICTE & AISHE directory ingestion
│   │       ├── evaluation_runner.py   # Benchmark execution & confusion matrix generator
│   │       ├── field_extractor.py     # Regex & heuristic key field parsing
│   │       ├── file_storage.py        # Disk storage & SHA-256 verification
│   │       ├── ocr_service.py         # Tesseract OCR wrapper & image preprocessing
│   │       ├── pdf_extractor.py       # PyMuPDF native text & structural extractor
│   │       └── synthetic_seeder.py    # 30-case synthetic benchmark seeder
│   └── tests/                 # Automated Pytest Suite (202 tests)
│       ├── conftest.py
│       ├── test_analytics.py
│       ├── test_cross_doc.py
│       ├── test_dashboard.py
│       ├── test_dataset_pipeline.py
│       ├── test_evaluation_runner.py
│       ├── test_real_data_review.py
│       └── test_validation.py
│
├── src/                       # Frontend React Application
│   ├── main.tsx               # React root mount
│   ├── App.tsx                # Routing, active page switching, global toast/alerts
│   ├── index.css              # Cherry Blossom Noir theme variables & Tailwind rules
│   ├── pages/                 # Full-Page Review Workspaces
│   │   ├── ActionQueuePage.tsx        # Prioritized scrutiny task queue
│   │   ├── AnalyticsPage.tsx          # Sequential charts, trends, risk distributions
│   │   ├── ApplicationReviewWorkspacePage.tsx # Detailed case inspection & side-by-side docs
│   │   ├── AuditEventsPage.tsx        # Comprehensive tamper-evident audit log
│   │   ├── EvaluationPage.tsx         # Benchmark confusion matrix & case drill-down
│   │   ├── EvidenceSearchPage.tsx     # Semantic & keyword statutory evidence search
│   │   ├── OverviewPage.tsx           # Executive dashboard & public reference directory
│   │   └── PipelinePage.tsx           # Document ingestion & pipeline health monitoring
│   ├── components/            # Reusable UI Components
│   │   ├── common/            # Modals (InstitutionalReferenceDetailModal, DataSources)
│   │   ├── dashboard/         # Directory view, priority cards, KPI widgets
│   │   ├── layout/            # TopBar, LeftNav, Footer
│   │   ├── review/            # DocumentViewer, CrossDocComparisonView, NotesTimeline
│   │   └── ui/                # StatusBadge, SeverityBadge, MetricCard, Button
│   ├── services/
│   │   └── api.ts             # Strongly typed Axios/Fetch service layer
│   └── utils/
│       └── downloadHelpers.ts # Client-side watermarked PDF dossier generator
│
├── docs/                      # Architectural & Integration Documentation
│   ├── api-contract.md
│   └── frontend-backend-integration.md
└── scripts/
    └── test_urls.py           # Verification script for official reference endpoints
```

---

## ⚡ Installation & Setup Guide

### Prerequisites
- **Node.js:** v18.0.0 or higher (v20+ recommended)
- **Python:** v3.10, v3.11, v3.12, or v3.13
- **Git:** Latest version
- *(Optional)* **Tesseract OCR:** Installed on system PATH if performing OCR on scanned images (native PDF parsing is active out of the box).

---

### Step 1: Clone the Repository

```bash
git clone https://github.com/namithsinghk142-ctrl/AICTE-VerifyAI.git
cd AICTE-VerifyAI
```

---

### Step 2: Backend Environment & Setup

1. **Create and activate a Python virtual environment:**
   ```bash
   # Windows (PowerShell)
   python -m venv .venv
   .venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install backend dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```

3. **Configure backend environment variables:**
   ```bash
   cp backend/.env.example backend/.env
   ```
   *Edit `backend/.env` if you wish to configure custom ports, database URLs, or Google OAuth keys.*

4. **Initialize database with pre-seeded datasets:**
   ```bash
   # Runs migrations, seeds 30 synthetic test cases, and imports 10 official reference HEIs
   python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
   ```
   *On initial startup, FastAPI automatically builds tables in `verifyai.db`, loads synthetic applications, and populates the public reference directory.*

---

### Step 3: Frontend Environment & Setup

1. **Install Node.js packages:**
   ```bash
   npm install
   ```

2. **Configure frontend environment variables:**
   ```bash
   cp .env.example .env
   ```
   *The default `VITE_API_BASE_URL=/api/v1` uses the Vite proxy, which forwards `/api` to the backend on port 8000. If you have an older `.env` with a full `http://localhost:8000` address, change it to `/api/v1`; otherwise login fails on `http://127.0.0.1:5173`.*

3. **Start the Vite development server:**
   ```bash
   npm run dev -- --port 5173
   ```

4. **Access the Application:**
   - **Frontend UI:** [http://127.0.0.1:5173/](http://127.0.0.1:5173/)
   - **Backend API:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
   - **Interactive Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🔐 Authentication & Reviewer Allowlist

AICTE VerifyAI enforces role-based access control. In development and review mode, authorized test accounts are pre-configured:

| Reviewer Role | Account Email | Password | Access Scope |
|---|---|---|---|
| **Lead Compliance Officer (SIH Judge Demo)** | `adhav.sri123@gmail.com` | `VerifyAI@Adhav123!` | Full scrutiny authority, dossier verification, escalation, and audit access (Pre-filled on login page) |
| **Review Officer** | `namithsceptile142@gmail.com` | `VerifyAI@Namith123!` | Scrutiny review, cross-document inspection, and clarification requests |

> **For SIH Judges:** When you visit the public website, Adhav's demo credentials (`adhav.sri123@gmail.com` / `VerifyAI@Adhav123!`) are pre-filled on the login page — click **Sign In** to immediately access the full reviewer workspace.

Every data route needs a login; only `/health` and `/auth/*` are open.

**Hosted version (Vercel + Render):** set `VITE_API_BASE_URL=/api/v1` in Vercel and redeploy. `vercel.json` then forwards `/api` to the backend, so the login cookie belongs to the site being visited and browsers that block third-party cookies keep the user signed in. On the backend, set your own `TOKEN_SECRET`, `VERIFYAI_ADHAV_PASSWORD` and `VERIFYAI_NAMITH_PASSWORD`: the defaults are public in this repository.

*Google OAuth 2.0 Sign-In is also supported when `GOOGLE_CLIENT_ID` and `VITE_GOOGLE_CLIENT_ID` are configured.*

---

## 🧪 Testing, Quality Assurance & Build Verification

The repository enforces strict continuous verification across backend test suites, frontend static analysis, and production build bundling:

### 1. Run Backend Automated Test Suite (202 Tests)
```bash
python -m pytest backend/tests/ -v
```
*Executes all unit, integration, and contract tests across analytics, cross-doc checks, evaluation runner, dataset isolation, and scrutiny lifecycles.*

### 2. Run Frontend Linter (Oxlint)
```bash
npm run lint
```
*Performs high-speed AST analysis across 82 TypeScript / React modules with zero errors.*

### 3. Build Production Bundle
```bash
npm run build
```
*Compiles TypeScript via `tsc -b` and bundles assets with Vite into `dist/`.*

---

## 🔒 Security, Data Governance & Ethical AI

1. **Data Minimization:** No Aadhaar numbers, personal phone numbers, or applicant banking credentials are required or persisted.
2. **Cryptographic Checksums:** Every uploaded document is fingerprinted on intake with **SHA-256** to prevent tampering or silent replacement.
3. **Tamper-Evident Audit Trail:** Each `AuditEvent` stores the SHA-256 of itself and of the entry before it. `GET /api/v1/applications/{id}/audit-trail/verify` reports the first entry that was edited, deleted or moved. Limits: the hash has no secret key, so someone who can rewrite the whole database could rebuild the chain, and removing only the newest entries is not noticed.
4. **Human Agency:** Machine learning and heuristic parsers serve exclusively as decision-support aids. AICTE VerifyAI never issues automated approvals or rejections without human officer sign-off.

---

## 🗺️ Roadmap & Implementation Status

- [x] **Phase 1:** Core document ingestion pipeline & PyMuPDF text extraction.
- [x] **Phase 2:** Regulatory rule validator grounded in AICTE APH 2024–2027.
- [x] **Phase 3:** Cross-document reconciliation engine for land deeds, NOCs, and area schedules.
- [x] **Phase 4:** Cherry Blossom Noir dark executive interface and responsive dashboard.
- [x] **Phase 5:** Dual-dataset architecture separating synthetic test cases from public reference HEIs.
- [x] **Phase 6:** Scrutiny Dossier Workspace modal with watermarked PDF report downloads.
- [x] **Phase 7:** Dynamic 24-case Evaluation Centre with interactive confusion matrix drill-down.
- [ ] **Phase 8 (Planned):** Native Hindi / Marathi bilingual OCR post-processing for regional land revenue certificates.
- [ ] **Phase 9 (Planned):** Direct integration with AICTE National Approval Portal via REST webhook connectors.

---

## 📜 License & Acknowledgments

- **Hackathon:** Smart India Hackathon (SIH 2026) — Problem Statement **SIH26261**.
- **Regulatory Reference:** All India Council for Technical Education (AICTE) — [Approval Process Handbook 2024–2027](https://www.aicte-india.org/sites/default/files/approval/APH%202024-27.pdf).
- **Public Data Sources:** [AICTE Approved Institutes Dashboard](https://facilities.aicte-india.org/dashboard/pages/angulardashboard.php#!/approved) and [AISHE HEI Directory](https://dashboard.aishe.gov.in/hedirectory/).
- **License:** Distributed under the MIT License. See `LICENSE` for details.
