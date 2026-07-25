from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi.testclient import TestClient

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path("/tmp/linkpulse-studio-pytest.db")
TEST_DB.unlink(missing_ok=True)
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "pytest-secret-key-with-more-than-32-characters"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["PROCESS_JOBS_INLINE"] = "true"
os.environ["DEMO_SEED_ENABLED"] = "false"
os.environ.pop("REDIS_URL", None)


@pytest.fixture(autouse=True)
def clean_database():
    from app.cache import reset_cache_for_tests
    from app.database import Base, engine
    from app.queueing import reset_queue_for_tests

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    reset_cache_for_tests()
    reset_queue_for_tests()
    yield


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "test@example.com",
            "password": "Password123!",
            "workspace_name": "Test Workspace",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def db_session() -> "Session":
    from app.database import SessionLocal

    with SessionLocal() as db:
        yield db
