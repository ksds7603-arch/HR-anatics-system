from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from uuid import uuid4
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.ai_engine import compute_diversity_analytics, generate_recommendations

_EXECUTOR = ThreadPoolExecutor(max_workers=2)
JOB_STATUS: dict[str, dict] = {}


def _execute_analysis(job_id: str, company_id: int) -> dict:
    JOB_STATUS[job_id] = {
        "job_id": job_id,
        "company_id": company_id,
        "status": "running",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    db = SessionLocal()
    try:
        recs = generate_recommendations(db, company_id)
        div = compute_diversity_analytics(db, company_id, persist=True)
        db.commit()
        result = {
            "job_id": job_id,
            "company_id": company_id,
            "status": "completed",
            "recommendations_created": len(recs),
            "diversity_employees_count": div["total_active_employees"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        JOB_STATUS[job_id] = result
        return result
    except Exception as exc:
        db.rollback()
        JOB_STATUS[job_id] = {"job_id": job_id, "company_id": company_id, "status": "failed", "error": str(exc)}
        raise
    finally:
        db.close()


def enqueue_analysis_job(company_id: int, run_async: bool = False) -> dict:
    job_id = uuid4().hex
    JOB_STATUS[job_id] = {"job_id": job_id, "company_id": company_id, "status": "queued"}
    if run_async and get_settings().environment != "test":
        _EXECUTOR.submit(_execute_analysis, job_id, company_id)
        return JOB_STATUS[job_id]
    return _execute_analysis(job_id, company_id)
