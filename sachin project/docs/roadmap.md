# Implementation Roadmap

| Phase | Scope | Key Deliverables |
|---|---|---|
| Phase 1 | Setup, Auth, Multi-Tenant DB | FastAPI skeleton, SQLAlchemy 24-table schema, Alembic, JWT + RBAC, tenant isolation, audit logging |
| Phase 2 | Org, Employees, Projects, Tasks | CRUD routers & services for companies, branches, departments, employees, projects, tasks |
| Phase 3 | CSV/Excel Pipeline & Daily Performance | Upload, preview, flexible mapping, validation, duplicate detection, weighted daily performance |
| Phase 4 | Weekly, Monthly & Historical Analytics | 7d/10d/30d/custom evaluations, trend regression, insufficient-data guardrails |
| Phase 5 | Resume Parsing & Skills Matching | PDF/DOCX extraction, skill CRUD/correction, Skills-to-Task Compatibility report |
| Phase 6 | AI Recommendation Engine & HR Reviews | 3 explainable recommendation workflows, training assignment, HR verification |
| Phase 7 | Workforce Diversity Analytics | Isolated diversity engine, k-anonymity suppression, hiring/composition trends |
| Phase 8 | Camera Integration & Computer Vision | Modular OpenCV service, encrypted RTSP config, privacy-safe zone activity |
| Phase 9 | Unified Engine & Exportable Reports | Combined CSV + Camera + Resume analysis, PDF/CSV/Excel exports, local background worker |
| Phase 10 | Frontend, Testing & Local Setup | Full 15-section React TS UI, comprehensive pytest suite, one-command local startup |
