# HR Analytics Employee Performance and Diversity Dashboard

An enterprise-grade, multi-tenant, local-first AI workforce analytics platform built with **FastAPI**, **SQLAlchemy + Alembic**, **Pandas / NumPy / Scikit-learn**, **OpenCV**, and **React + TypeScript**.

The platform empowers HR managers, project managers, and company administrators to evaluate daily employee performance, analyze skills-to-task compatibility from resumes, review explainable AI recommendations, monitor isolated workforce diversity metrics, and export verified PDF/CSV/Excel reports—without requiring Docker or external cloud brokers.

---

## Table of Contents

1. [Why This Project Was Built (Purpose)](#1-why-this-project-was-built-purpose)
2. [How It Works (Data Pipeline & AI Scoring)](#2-how-it-works-data-pipeline--ai-scoring)
3. [Architecture Overview](#3-architecture-overview)
4. [Core Capabilities & Ethical Guardrails](#4-core-capabilities--ethical-guardrails)
5. [Technology Stack & Dependencies](#5-technology-stack--dependencies)
6. [Project Folder Structure](#6-project-folder-structure)
7. [Database Schema (24 Tables)](#7-database-schema-24-tables)
8. [User Roles & Permissions (RBAC)](#8-user-roles--permissions-rbac)
9. [API Modules Reference (16 Routers)](#9-api-modules-reference-16-routers)
10. [Frontend Modules (15 Sections)](#10-frontend-modules-15-sections)
11. [Fresh System Installation Guide](#11-fresh-system-installation-guide)
12. [Running the Application](#12-running-the-application)
13. [Step-by-Step Interface & Operations Guide (Login to Reports)](#13-step-by-step-interface--operations-guide-login-to-reports)
14. [Switching to PostgreSQL 16 (Optional)](#14-switching-to-postgresql-16-optional)
15. [Environment Variables Reference](#15-environment-variables-reference)
16. [Running Automated Tests & Verification Checklist](#16-running-automated-tests--verification-checklist)
17. [Troubleshooting](#17-troubleshooting)

---

## 1. Why This Project Was Built (Purpose)

Traditional HR spreadsheets, attendance registers, and standalone task trackers fail modern offices, factories, and warehouses in five critical ways:

1. **Manual Reporting Overhead**: HR and project managers spend hours compiling daily Excel sheets without standardized historical comparisons across days, weeks, or months.
2. **Unfair Quantity-Only Metrics**: Judging employees strictly by task count ignores task difficulty, deadline pressure, dependency blockers, missing resources, and approved leave.
3. **Disconnected Resume & Role Data**: Organizations rarely compare an employee's actual resume skills against their assigned daily tasks to detect skill gaps or better-suited roles.
4. **Hasty Single-Day Judgments**: Short-term dips are often mislabeled as poor capability without sufficient multi-day evaluation windows.
5. **Privacy & Bias Risks**: Workforce diversity numbers or camera monitoring can be misused if merged into individual performance scoring or facial recognition.

**Goal of this platform**: Reduce manual HR/PM workload by unifying **CSV/Excel task analysis**, **resume skill compatibility**, **optional privacy-safe camera zone evidence**, and **isolated diversity reporting** into one transparent, human-reviewed decision-support system.

---

## 2. How It Works (Data Pipeline & AI Scoring)

1. **Ingestion & Standardization**:
   - **Excel / CSV Upload (`csv_pipeline.py`)**: Reads `.xlsx`, `.xls`, or `.csv`, maps columns flexibly, validates required fields and dates, generates a SHA-256 `row_fingerprint` per `(company, employee, date, task, project)` to block duplicate imports, and writes clean rows to `daily_task_records`.
   - **Resume Parsing (`resume_parser.py`)**: Extracts text from `.pdf` and `.docx` resumes into structured skills, education, certifications, and experience (`employee_resumes`, `employee_skills`). Both HR and employees can correct skills anytime.
   - **Modular Camera CV (`camera_cv.py`)**: Runs OpenCV edge/contour and optional HOG/MediaPipe detection on live webcam snapshots, local devices (`local://0`), or RTSP streams—without facial recognition or emotion detection—writing `camera_events` and `activity_summaries`.
2. **Centralized Python AI Engine (`ai_engine.py`)**:
   - **Daily Weighted Score (`0–100`)**:
     - Applies complexity weights (`low=0.8`, `medium=1.0`, `high=1.35`, `critical=1.6`) and priority weights (`low=0.9`, `medium=1.0`, `high=1.2`, `urgent=1.35`).
     - Combines `60%` complexity/priority-weighted completion + `25%` deadline adherence + `15%` effort efficiency (`estimated_hours / actual_hours`) + mitigation buffers when `dependencies_blocked`, `resource_constrained`, or `on_leave` are flagged.
     - Attaches `camera_supporting_ratio` (`data_source = "csv+camera"`) strictly as supporting context when camera summaries exist for that day.
   - **Multi-Period Trend Engine**: Uses Scikit-learn `LinearRegression` across `daily`, `7d`, `10d`, `30d`, or `custom` ranges (`improving` if slope `>= +0.8/day`, `declining` if `<= -0.8/day`, otherwise `consistent`). Enforces **`Insufficient Data for Reliable Assessment`** if active days `< MIN_EVALUATION_DAYS` (default `5`).
   - **Skills-to-Task Compatibility**: Scores `65%` exact required-skill overlap + `35%` TF-IDF cosine similarity (`TfidfVectorizer`), surfacing missing skills and alternative roles.
   - **Explainable Recommendations**: Outputs `training_required`, `role_or_task_change`, or `hr_review` with evidence, alternative explanations, confidence level, and `hr_verification_status = "pending_review"` so humans always make final decisions.
   - **Isolated Diversity Engine**: Queries active employee demographics separately from performance tables and masks small sensitive buckets (`< DIVERSITY_MIN_GROUP_SIZE`, default `5`) as `"Suppressed (<5 employees)"`.

---

## 3. Architecture Overview

```text
+-------------------------------------------------------------------------+
|                           DATA INPUT LAYER                              |
|  - Excel / CSV Daily Task Uploads (.xlsx, .xls, .csv) [Priority 1]      |
|  - Employee Resumes (.pdf, .docx) & Skill Corrections                   |
|  - Local Webcam / Wireless IP Cameras (local://0, RTSP, ONVIF)          |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                       PROCESSING & STORAGE LAYER                        |
|  - csv_pipeline.py   : Preview, flexible mapping, validation, SHA-256   |
|                        duplicate prevention -> daily_task_records       |
|  - resume_parser.py  : PDF/DOCX extraction -> employee_resumes/skills   |
|  - camera_cv.py      : OpenCV privacy-safe zone activity -> summaries   |
|  - storage.py        : Local ./storage disk (optional S3 support)       |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|               CENTRALIZED PYTHON AI ANALYSIS ENGINE (9 Modules)         |
|  1. Daily Performance Engine      6. Performance Trend Engine (Linear)  |
|  2. Historical Performance Engine 7. Diversity Analytics (Isolated)     |
|  3. Task Complexity Engine        8. AI Recommendation Engine           |
|  4. Resume Analysis Engine        9. Report Generation Engine           |
|  5. Skills Matching Engine (TF-IDF + Skill Overlap)                     |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|                           PRESENTATION & EXPORT                         |
|  - FastAPI REST API (/api/*) + Compiled React TypeScript SPA            |
|  - Role-Based Dashboards, Interactive SVG Charts, PDF/CSV/Excel Exports |
+-------------------------------------------------------------------------+
```

Additional technical design notes live in:
- [docs/architecture.md](docs/architecture.md)
- [docs/database_design.md](docs/database_design.md)
- [docs/roadmap.md](docs/roadmap.md)

---

## 4. Core Capabilities & Ethical Guardrails

- **CSV / Excel Daily Performance (Priority 1)**:
  - Upload `.csv`, `.xlsx`, or `.xls`, preview rows, customize column mappings, and download sample templates (`/api/csv/sample-template`).
  - Row-level validation (`csv_import_errors`) and SHA-256 `row_fingerprint` duplicate prevention.
  - Weighted scoring accounts for `task_complexity`, `priority`, `deadline` adherence, `estimated_hours` vs `actual_hours`, `on_leave`, `dependencies_blocked`, and `resource_constrained`—never task count alone.
- **Multi-Period Evaluations & Guardrails**:
  - Supports Daily, 7-Day, 10-Day, 30-Day, and Custom date ranges using Scikit-learn `LinearRegression` trend slopes (`improving`, `declining`, `consistent`).
  - Automatically outputs **`Insufficient Data for Reliable Assessment`** whenever evaluated days are below `MIN_EVALUATION_DAYS` (default `5`).
- **Resume Parsing & Skills Compatibility**:
  - Parses PDF (`pypdf`) and DOCX (`python-docx`) resumes, lets HR and employees edit/verify extracted skills, and computes Skills-to-Task Compatibility scores using exact skill matching + TF-IDF cosine similarity.
- **Explainable AI HR Recommendations**:
  - Three structured outputs (`training_required`, `role_or_task_change`, `hr_review`), each containing `employee_id`, `evaluation_period`, `data_sources_json`, `performance_summary`, `identified_concern`, `supporting_evidence_json`, `possible_explanations_json`, `confidence_level`, `recommended_action`, and `hr_verification_status`.
  - AI never terminates employees, reduces pay, or makes automated disciplinary decisions.
- **Isolated Workforce Diversity Analytics**:
  - Completely decoupled from performance scoring and AI recommendations.
  - Enforces a k-anonymity minimum group-size threshold (`DIVERSITY_MIN_GROUP_SIZE`, default `5`) to suppress small sensitive demographic buckets (`gender`, `age_group`) against re-identification.
- **Modular Privacy-Preserving Camera Analysis**:
  - Supports live browser webcam capture, local PC OpenCV devices (`local://0`), and encrypted RTSP/ONVIF stream URLs (Fernet encryption).
  - Facial recognition and emotion detection are disabled by default; visual observations act strictly as supporting context (`csv+camera`) alongside task records.

---

## 5. Technology Stack & Dependencies

### System Prerequisites (Required on New Machine)
| Software | Required Version | Purpose |
|---|---|---|
| **Python** | 3.11 – 3.13 (tested on 3.13.12) | FastAPI backend, AI engine, OpenCV, Alembic |
| **Node.js & npm** | Node 20+ / npm 10+ (tested on v24.14.1) | React TypeScript frontend build & dev server |
| **PostgreSQL** *(Optional)* | 15 or 16 | Production/multi-user DB (SQLite works out of the box) |

### Backend Python Packages (`backend/requirements.txt`)
- **Web & API**: `fastapi>=0.115.0`, `uvicorn[standard]>=0.32.0`, `pydantic-settings>=2.6.0`, `python-multipart>=0.0.12`
- **Database & Migrations**: `sqlalchemy>=2.0.36`, `alembic>=1.14.0`, `psycopg[binary]>=3.2.0`
- **Auth & Security**: `PyJWT>=2.9.0`, `bcrypt>=4.2.0`, `cryptography>=43.0.0`
- **Data Science & ML**: `pandas>=2.2.3`, `numpy>=2.1.0`, `scikit-learn>=1.5.2`
- **Documents, Excel & PDF Reports**: `openpyxl>=3.1.5`, `pypdf>=5.1.0`, `python-docx>=1.1.2`, `reportlab>=4.2.5`
- **Computer Vision**: `opencv-python-headless>=4.10.0.84` *(optional `mediapipe` if running on Python 3.11/3.12)*
- **Testing**: `httpx>=0.27.2`, `pytest>=8.3.3`

### Frontend Packages (`frontend/package.json`)
- **Runtime**: `react@^19.0.0`, `react-dom@^19.0.0`, `react-router-dom@^7.1.0`, `lucide-react@^0.468.0`
- **Build / Dev**: `typescript@^5.7.2`, `vite@^6.0.5`, `@vitejs/plugin-react@^4.3.4`, `@types/react`, `@types/react-dom`

---

## 6. Project Folder Structure

```text
sachin project/
├── .env.example                 # Template configuration for local/PostgreSQL setups
├── .env                         # Active local configuration (auto-created by setup script)
├── .gitignore
├── README.md
├── setup_local.ps1              # Automated fresh-machine installer (Windows PowerShell)
├── setup_local.bat              # Double-click installer wrapper for Windows
├── start_local.ps1              # Builds frontend, migrates DB, launches http://127.0.0.1:8000
├── start_local.bat              # Double-click app launcher for Windows
├── docs/
│   ├── architecture.md
│   ├── database_design.md
│   └── roadmap.md
├── sample_data/
│   └── sample_daily_tasks.xlsx  # Ready-to-upload sample Excel task file
├── backend/
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   │       └── 7c2553d92a2c_initial_schema.py
│   ├── app/
│   │   ├── main.py              # FastAPI app + SPA frontend static serving
│   │   ├── core/                # config, database, security, deps, storage, rate_limit, audit
│   │   ├── models/              # 24 SQLAlchemy ORM models across 5 modules
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── services/            # ai_engine, csv_pipeline, resume_parser, camera_cv, reports, jobs, crud, seed_demo
│   │   └── api/                 # 16 FastAPI routers (/api/*)
│   └── tests/                   # 9 pytest modules (unit, API, isolation, RBAC, AI, CV, load)
└── frontend/
    ├── index.html
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── main.tsx
        ├── index.css
        ├── api/client.ts
        ├── context/AuthContext.tsx
        ├── components/          # Layout, Charts, UiPrimitives
        └── pages/               # LoginPage + 15 enterprise dashboard views
```

---

## 7. Database Schema (24 Tables)

All tenant-owned tables enforce `company_id` foreign keys, composite unique constraints, and indexes (see [docs/database_design.md](docs/database_design.md)):

- **Multi-Tenant & Governance**: `companies`, `subscriptions`, `branches`, `departments`, `audit_logs`
- **Workforce & Resumes**: `users`, `employees`, `employee_resumes`, `employee_skills`
- **Projects, Tasks & CSV/Excel**: `projects`, `tasks`, `task_assignments`, `csv_imports`, `csv_import_errors`, `daily_task_records`
- **Modular Camera CV**: `cameras`, `camera_events`, `activity_summaries`
- **AI Analytics, HR & Diversity**: `performance_metrics`, `performance_evaluations`, `ai_recommendations`, `training_records`, `hr_reviews`, `diversity_aggregates`

---

## 8. User Roles & Permissions (RBAC)

| Role | Access Scope |
|---|---|
| `super_admin` | Manage all companies, switch tenants, monitor subscriptions & audit logs |
| `company_admin` | Manage company profile, branches, departments, users, cameras, all company reports |
| `hr_manager` | Manage employees, upload/verify resumes, view diversity analytics, verify AI recommendations, assign training, manage HR reviews |
| `project_manager` | Manage projects/tasks, upload CSV/Excel task records, view team reports & camera zones (sensitive personal fields masked) |
| `employee` | View own profile, tasks, performance, skills compatibility, training, recommendations, edit own skills, submit HR review explanations |

---

## 9. API Modules Reference (16 Routers)

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs` when running:

- `/api/auth` — Register company, login, current user (`/me`), change password, tenant user creation, audit logs
- `/api/companies` — Company list/profile/settings, subscription, branches
- `/api/departments` — Department CRUD
- `/api/employees` — Searchable/paginated employees, full employee profile aggregation
- `/api/projects` — Project CRUD
- `/api/tasks` — Task catalog & task assignments
- `/api/csv` — Sample template download, preview, column-mapped upload, import history, row errors, daily task records
- `/api/resumes` — PDF/DOCX resume upload, skill editing/verification, Skills-to-Task Compatibility report
- `/api/cameras` — Encrypted camera config, stream test, event ingest, OpenCV frame analysis, local device capture, summaries
- `/api/analysis` — Background AI run trigger, job status, task complexity breakdown, role-adaptive dashboard KPIs, dev-only demo seeder
- `/api/performance` — Daily metrics, multi-period employee evaluations, department comparison
- `/api/diversity` — Privacy-protected aggregate distributions & snapshots
- `/api/recommendations` — List, generate, and HR-verify recommendations
- `/api/training` — Assign & track training records
- `/api/hr` — HR reviews & employee explanations
- `/api/reports` — Export `daily`, `weekly`, `monthly`, `department`, `skills_compatibility`, `training`, `diversity`, `hr_review` as **PDF**, **CSV**, or **Excel (.xlsx)**
- `/health` — Server health endpoint

---

## 10. Frontend Modules (15 Sections)

1. **Dashboard** — Real DB KPIs, performance trend chart, department comparison, AI trigger
2. **Companies** — Company profile, subscription details, branches, tenant switcher
3. **Employees** — Search/filter directory, onboarding form, full Employee Profile modal
4. **Departments** — Department management & score comparison chart
5. **Projects** — Projects, task definitions (`required_skills`, `complexity`), complexity analytics
6. **Daily Performance** — Daily metrics table + 7d/10d/30d evaluation & trend slope
7. **Camera Analysis** — Live browser webcam capture, OpenCV device capture, snapshot test, RTSP/local camera registration
8. **CSV/Excel Management** — Sample template download, file preview, column mapper, error inspector, stored task table
9. **Resume Analysis** — PDF/DOCX upload, interactive skill editor, compatibility report
10. **AI Recommendations** — Explainable cards with evidence, explanations, confidence, HR approval controls
11. **Diversity Dashboard** — Isolated donut/bar charts with minimum group-size privacy notice
12. **Performance Reports** — One-click PDF, CSV, and Excel exports
13. **Training Management** — Assign & update employee training progress
14. **HR Reviews** — Open/resolve reviews & employee explanation input
15. **Settings** — Analytics/privacy thresholds, RBAC user management, password update, security audit logs

---

## 11. Fresh System Installation Guide

### Option A: One-Click Automated Setup (Windows)

1. Install **Python (3.11–3.13)** from https://www.python.org/downloads/ *(check "Add Python to PATH")*.
2. Install **Node.js (20 LTS or newer)** from https://nodejs.org/.
3. Copy or clone the project folder to the target PC.
4. Double-click **`setup_local.bat`** (or run in PowerShell):
   ```powershell
   .\setup_local.ps1
   ```
   This automatically creates `.env`, builds `backend/.venv`, installs all Python & Node dependencies, runs Alembic migrations, and compiles the frontend.

### Option B: Manual Setup (Windows / macOS / Linux)

#### 1. Configure Environment
```bash
cp .env.example .env
```
*(On Windows PowerShell: `Copy-Item .env.example .env`)*

#### 2. Install Backend Dependencies & Migrate Database
**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
cd ..
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
cd ..
```

#### 3. Install & Build Frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

---

## 12. Running the Application

### Mode 1: Single Unified Local Server (Recommended)
- **Windows**: Double-click **`start_local.bat`** or run `.\start_local.ps1`.
- **macOS / Linux**:
  ```bash
  cd backend
  source .venv/bin/activate
  uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```
Open **http://127.0.0.1:8000** in your browser.
- First-time users can click **Register Company** to create an admin workspace.
- In development mode (`ENVIRONMENT=development`), you can click **Load 10 Demo Employees** on the Dashboard or upload `sample_data/sample_daily_tasks.xlsx` on **CSV/Excel Management**.

### Mode 2: Separate Hot-Reload Dev Servers
- **Terminal 1 (Backend on port 8000)**:
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
  ```
- **Terminal 2 (Frontend on port 5173)**:
  ```powershell
  cd frontend
  npm run dev
  ```
Open **http://localhost:5173** (Vite proxies `/api` and `/health` to `127.0.0.1:8000`).

---

## 13. Step-by-Step Interface & Operations Guide (Login to Reports)

### Step 1 — First-Time Registration & Re-Login
1. Open **http://127.0.0.1:8000** in Chrome or Edge.
2. On the login card, click **Register Company**.
3. Enter **Company Name**, **Industry**, **Administrator Full Name**, **Work Email**, and **Password** (minimum 8 characters), then click **Create Company Workspace**.
4. Your company workspace (`company_admin` account + hashed password) is saved permanently in `backend/hr_analytics_local.db`.
5. **Re-Login & Browser Save Password**:
   - Your active session persists for 7 days (`ACCESS_TOKEN_EXPIRE_MINUTES=10080`).
   - Keep **Remember email on this browser** checked so your work email stays pre-filled after clicking **Logout**; allow Chrome/Edge's native password prompt to autofill your password on **Sign In**.
   - To update your password later or create additional role accounts (`hr_manager`, `project_manager`, `employee`, `company_admin`), go to **Settings**.

### Step 2 — Set Up Organization or Load Demo Data
- **Real Company Setup**:
  1. Open **Companies** → add **Branches** (e.g., `HQ Campus`, `Plant 1`).
  2. Open **Departments** → create departments (`Engineering`, `Manufacturing`, `Warehouse`).
  3. Open **Employees** → add employees (or auto-create them from Excel/CSV upload).
  4. Open **Projects** → add projects and task definitions with `required_skills` and `complexity`.
- **Quick Local Demo (`ENVIRONMENT=development` only)**:
  - On **Dashboard**, click **Load 10 Demo Employees** to populate 10 sample employees (`EMP001`–`EMP010`), 70 daily task records, resumes, skills, cameras, AI recommendations, and diversity aggregates.

### Step 3 — Excel / CSV Daily Task Upload & Analysis (Priority 1)
1. Open **CSV/Excel Management** from the left sidebar.
2. Click **Download Sample Excel (.xlsx)** (or select `sample_data/sample_daily_tasks.xlsx` or your own `.xlsx`/`.xls`/`.csv`).
3. Choose the file and click **Preview & Auto-Map Columns**.
4. Verify or adjust column mappings (`employee_id`, `task_name`, `assigned_date`, `assigned_quantity`, `completed_quantity`, `task_complexity`, `priority`, `estimated_hours`, `actual_hours`, `deadline`, `on_leave`, `dependencies_blocked`, `resource_constrained`).
5. Keep **Auto-create employees & departments** checked if importing new employee IDs, then click **Validate, Import & Analyze**.
6. Check **Import History**:
   - Duplicate rows are automatically skipped via SHA-256 fingerprinting.
   - If any rows fail validation (bad date, negative quantity, missing required field), click **View Errors** to inspect exact row numbers and messages.
7. View computed metrics immediately in **Daily Performance** and **Dashboard**.

### Step 4 — Multi-Period Performance & Trend Checks
1. Open **Daily Performance**.
2. Filter by employee or inspect all daily records (`completion_rate`, `complexity_weighted_score`, `on_time_rate`, `data_source`).
3. Select an employee and period (**Daily**, **7-Day**, **10-Day**, **30-Day**), then click **Evaluate Period** to view trend direction (`improving`, `declining`, `consistent`) and slope—or **`Insufficient Data for Reliable Assessment`** if fewer than 5 evaluated days exist.

### Step 5 — Resume Parsing & Skills-to-Task Compatibility
1. Open **Resume Analysis** and select an employee.
2. Upload a `.pdf` or `.docx` resume and click **Upload & Parse Resume**.
3. Review extracted skills, click badges to remove incorrect items or add missing skills, and click **Save & HR Verify**.
4. Review the **Skills-to-Task Compatibility Report** showing `compatibility_score`, matched skills, missing skills, training recommendations, and alternative role suggestions.

### Step 6 — AI Recommendations, Training & HR Reviews
1. Open **AI Recommendations** and click **Generate Recommendations** (or **Run Centralized AI Analysis** on **Dashboard**).
2. Filter by **Training Required**, **Role / Task Change**, or **HR Review**.
3. Inspect each card's performance summary, supporting evidence, possible explanations, confidence %, and recommended action.
4. Click **Approve**, **Needs Follow-up**, or **Dismiss** (mandatory human review).
5. Use **Training Management** to assign training topics and track completion, and **HR Reviews** for manager notes and employee explanations (**Save Explanation** / **Resolve Review**).

### Step 7 — Live Webcam & IP Camera Analysis
1. Open **Camera Analysis**.
2. Click **Quick Register Local Camera** (or register a camera with `local://0` or an `rtsp://...` stream URL).
3. Test live CV in one of three ways:
   - **Browser Webcam**: Select camera (and optional employee) → **Start Live Webcam** → **Capture & Analyze Live Frame** (or enable **Auto-analyze every 5s**).
   - **Backend OpenCV Device**: Click **Capture OpenCV Frame** on a registered `local://0` / RTSP camera.
   - **Snapshot Upload**: Upload a `.png`/`.jpg` frame and click **Analyze Snapshot**.
4. Confirm **Daily Supporting Activity Summaries** updates and merges into **Daily Performance** as `csv+camera`.

### Step 8 — Workforce Diversity & Exportable Reports
1. Open **Diversity Dashboard** (accessible to `super_admin`, `company_admin`, `hr_manager`) to inspect isolated demographic charts and verify small-group privacy suppression.
2. Open **Performance Reports** and download any of the 8 report types in **PDF**, **CSV**, or **Excel (.xlsx)**—each includes the evaluation period and calculation methodology.

---

## 14. Switching to PostgreSQL 16 (Optional)

By default, the app stores data locally in `backend/hr_analytics_local.db` (SQLite) for zero-configuration setup. To use PostgreSQL 16:

1. Create an empty database (e.g. `hr_analytics`) in PostgreSQL.
2. Update `.env`:
   ```env
   DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/hr_analytics
   ```
3. Run migrations:
   ```powershell
   cd backend
   .\.venv\Scripts\alembic.exe upgrade head
   ```

---

## 15. Environment Variables Reference

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` | `development` | Set to `production` to disable demo seeding |
| `DATABASE_URL` | `sqlite:///./hr_analytics_local.db` | SQLite path or `postgresql+psycopg://...` URI |
| `JWT_SECRET_KEY` | *(change in prod)* | Secret key (32+ chars) for signing JWT tokens |
| `ENCRYPTION_KEY` | `""` | Optional Fernet key for camera URL encryption |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `10080` | Token lifetime in minutes (default 7 days) |
| `STORAGE_BACKEND` | `local` | `local` disk (`./storage`) or `s3` |
| `LOCAL_STORAGE_DIR` | `./storage` | Directory for uploaded Excel/CSV and resumes |
| `MIN_EVALUATION_DAYS` | `5` | Minimum active days before AI rates performance |
| `DIVERSITY_MIN_GROUP_SIZE` | `5` | Minimum demographic bucket size before suppression |
| `RATE_LIMIT_PER_MINUTE` | `180` | Per-IP API rate limit |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed browser origins |

---

## 16. Running Automated Tests & Verification Checklist

All automated tests run against isolated temporary SQLite databases (never touching `hr_analytics_local.db` or production data):

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Test suites include:
- `test_auth_rbac_isolation.py` — 24-table schema, multi-tenant isolation, RBAC, password updates, whitespace-trimmed re-login
- `test_csv_pipeline.py` — CSV/Excel preview, validation, duplicate detection, sample template download
- `test_resume_skills.py` — DOCX parsing, skill editing, compatibility scoring
- `test_ai_engine.py` — Insufficient-data guardrail, trends, AI recommendations, HR verification
- `test_diversity.py` — Diversity isolation & k-anonymity privacy suppression
- `test_cameras_cv.py` — Encrypted camera config, OpenCV frame analysis, `local://0` test, `csv+camera` fusion
- `test_org_hr_training_pdf.py` — Branches, projects, tasks, PDF resumes, training, HR reviews, audit logs
- `test_reports_jobs_load.py` — 250-row batch load, background jobs, PDF/CSV/XLSX exports, SPA serving, dev seeder

### Complete Manual Verification Checklist ("Check All Things")
- [ ] `GET http://127.0.0.1:8000/health` returns `{"status": "ok"}`
- [ ] `http://127.0.0.1:8000/docs` opens interactive Swagger UI for all 16 API modules
- [ ] Company registration + logout + re-login succeeds and persists across server restarts
- [ ] Excel/CSV upload detects duplicates and logs invalid rows without failing valid rows
- [ ] Employees with `< 5` evaluated days display `Insufficient Data for Reliable Assessment`
- [ ] Resume PDF/DOCX upload extracts skills, allows editing, and updates compatibility %
- [ ] AI recommendations list supporting evidence, explanations, confidence, and require HR verification
- [ ] Diversity Dashboard hides/suppresses sensitive buckets smaller than `DIVERSITY_MIN_GROUP_SIZE`
- [ ] Camera analysis records `csv+camera` supporting ratio with `facial_recognition_executed = false`
- [ ] PDF, CSV, and Excel reports download cleanly with period & methodology headers
- [ ] `pytest -v` passes all 9 test suites and `npm run build` in `frontend/` completes with 0 TypeScript errors

---

## 17. Troubleshooting

- **PowerShell blocks `.ps1` scripts (`ExecutionPolicy`)**: Use `start_local.bat` / `setup_local.bat`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **Microsoft Store Python alias error on Windows**: Install official Python from python.org and re-run `setup_local.bat` (which automatically skips the `WindowsApps` stub).
- **Port 8000 already in use**: Run uvicorn with `--port 8001` and access `http://127.0.0.1:8001`.
- **Browser webcam permission denied**: Ensure you open `http://127.0.0.1:8000` or `http://localhost:5173` (secure local origin) and allow camera access in browser site settings.
