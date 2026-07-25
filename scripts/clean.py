from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in ROOT.rglob("__pycache__"):
    shutil.rmtree(path, ignore_errors=True)
for path in [ROOT / ".pytest_cache", ROOT / ".ruff_cache", ROOT / "htmlcov"]:
    shutil.rmtree(path, ignore_errors=True)
for path in [ROOT / ".coverage"]:
    path.unlink(missing_ok=True)
print("Temporary files removed.")
