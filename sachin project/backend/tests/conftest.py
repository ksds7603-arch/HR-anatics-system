import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def test_session_factory(tmp_path):
    db_file = tmp_path / "test_hr.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine, TestingSessionLocal
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(test_session_factory):
    _engine, TestingSessionLocal = test_session_factory
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(test_session_factory, db_session, tmp_path, monkeypatch):
    engine, TestingSessionLocal = test_session_factory
    from app import main as main_mod
    from app.core import database as db_mod
    from app.core.storage import storage
    from app.services import jobs as jobs_mod

    monkeypatch.setattr(storage, "root", tmp_path / "storage")
    storage.root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(db_mod, "engine", engine)
    monkeypatch.setattr(main_mod, "engine", engine)
    monkeypatch.setattr(db_mod, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(jobs_mod, "SessionLocal", TestingSessionLocal)

    def _override_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_company(client: TestClient, name: str, email: str, password: str = "StrongPass123!") -> dict:
    resp = client.post(
        "/api/auth/register-company",
        json={
            "company_name": name,
            "industry": "Manufacturing",
            "admin_name": f"{name} Admin",
            "admin_email": email,
            "password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
