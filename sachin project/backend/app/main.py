from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api import (
    analysis,
    auth,
    cameras,
    companies,
    csv_imports,
    departments,
    diversity,
    employees,
    hr,
    performance,
    projects,
    recommendations,
    reports,
    resumes,
    tasks,
    training,
)
from app.core.config import ROOT_DIR, get_settings
from app.core.database import Base, engine
from app.core.rate_limit import RateLimitMiddleware
import app.models  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth.router,
    companies.router,
    departments.router,
    employees.router,
    projects.router,
    tasks.router,
    csv_imports.router,
    resumes.router,
    cameras.router,
    analysis.router,
    performance.router,
    diversity.router,
    recommendations.router,
    training.router,
    hr.router,
    reports.router,
):
    app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}


# Serve built React frontend locally when frontend/dist exists (no separate proxy/Docker needed)
_DIST_DIR = ROOT_DIR / "frontend" / "dist"
if _DIST_DIR.exists():
    app.mount("/assets", StaticFiles(directory=_DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = _DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_DIST_DIR / "index.html")
