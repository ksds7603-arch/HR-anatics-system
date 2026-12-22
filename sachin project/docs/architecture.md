# System Architecture — HR Analytics Employee Performance and Diversity Dashboard

## 1. Local Modular Architecture (No Docker Required)

The platform runs natively on the local machine with modular separation between ingestion, analytical computation, database storage, and presentation:

1. **Data Input Layer**
   - **CSV / Excel Pipeline (Priority 1)**: Upload, file preview, flexible column mapping, validation, duplicate prevention, and error diagnostics.
   - **Camera Analysis Pipeline (Modular Option A)**: Local/LAN RTSP/ONVIF camera registration with encrypted credentials, health checks, work-zone mapping, OpenCV privacy-preserving activity extraction (no facial recognition or emotion detection by default).
   - **Resume & HR Records**: PDF/DOCX resume upload, skill extraction, employee/HR verification & corrections, and department/project/task definitions.

2. **Processing & Standardization Layer**
   - `csv_pipeline.py` normalizes uploaded rows into standardized `daily_task_records`.
   - `camera_cv.py` transforms visual zone observations into standardized `activity_summaries` and `camera_events` (supporting evidence only).
   - `resume_parser.py` extracts skills, education, experience, certifications, and projects into `employee_resumes` and `employee_skills`.

3. **Centralized Python AI Analysis Engine (`ai_engine.py`)**
   Powered by Pandas, NumPy, and Scikit-learn across 9 cohesive components:
   1. Daily Performance Engine (complexity, priority, deadlines, hours efficiency, blocker mitigation)
   2. Historical Performance Engine (Daily, 7d, 10d, 30d, custom windows + insufficient-data guardrails)
   3. Task Complexity Engine
   4. Resume Analysis Engine
   5. Skills Matching Engine (exact overlap + TF-IDF cosine similarity)
   6. Performance Trend Engine (`LinearRegression` slope classification)
   7. Diversity Analytics Engine (strictly isolated, k-anonymity minimum group-size suppression)
   8. AI Recommendation Engine (`training_required`, `role_or_task_change`, `hr_review` with human verification)
   9. Report Generation Engine (PDF, CSV, Excel exports)

4. **Local Runtime Topology**
   - **FastAPI Backend (`127.0.0.1:8000`)**: Serves all 16 `/api/*` modules and optionally serves the compiled React SPA (`frontend/dist`).
   - **React + Vite Frontend (`localhost:5173` in dev / bundled in `frontend/dist`)**.
   - **Database**: Local SQLite (`hr_analytics_local.db`) or Local PostgreSQL 16 (`localhost:5432`) managed with Alembic migrations.
   - **Local File Storage (`./storage`)** and **Local ThreadPool Worker (`jobs.py`)**.
