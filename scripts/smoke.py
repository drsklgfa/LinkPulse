from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "smoke-secret-key-with-more-than-32-characters")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.gettempdir()}/linkpulse-smoke.db")
os.environ.setdefault("PROCESS_JOBS_INLINE", "true")
os.environ.setdefault("DEMO_SEED_ENABLED", "false")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        health.raise_for_status()
        register = client.post("/api/auth/register", json={"name": "Smoke Test", "email": "smoke@example.com", "password": "SmokePass123!", "workspace_name": "Smoke"})
        if register.status_code == 409:
            login = client.post("/api/auth/login", json={"email": "smoke@example.com", "password": "SmokePass123!"})
            login.raise_for_status()
            tokens = login.json()
        else:
            register.raise_for_status()
            tokens = register.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        link = client.post("/api/links", headers=headers, json={"title": "Smoke Link", "destination_url": "https://example.com"})
        if link.status_code not in {201, 409}:
            link.raise_for_status()
        print("Smoke test passed.")


if __name__ == "__main__":
    main()
