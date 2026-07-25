from __future__ import annotations

import ast
import json
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
    "Dockerfile", "compose.yml", ".env.example", "requirements.txt", "pyproject.toml",
    "app/main.py", "app/worker.py", "app/static/index.html", "app/static/assets/app.js",
    ".github/workflows/ci.yml", ".github/workflows/pages.yml", "docs/architecture.md",
]


class Parser(HTMLParser):
    pass


def main() -> int:
    errors: list[str] = []
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            errors.append(f"Missing required file: {relative}")
    for path in ROOT.rglob("*.py"):
        if ".venv" in path.parts:
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            errors.append(f"Python syntax error in {path.relative_to(ROOT)}: {exc}")
    try:
        Parser().feed((ROOT / "app/static/index.html").read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"HTML parser error: {exc}")
    if shutil_which := __import__("shutil").which("node"):
        result = subprocess.run([shutil_which, "--check", str(ROOT / "app/static/assets/app.js")], capture_output=True, text=True)
        if result.returncode:
            errors.append(result.stderr.strip())
    try:
        data = json.loads((ROOT / "checkpoint-manifest.json").read_text()) if (ROOT / "checkpoint-manifest.json").exists() else None
        if data and data.get("version") != "1.0.0":
            errors.append("Manifest version must be 1.0.0")
    except Exception as exc:
        errors.append(f"Manifest is invalid: {exc}")
    if errors:
        print("Repository validation failed:")
        for error in errors:
            print(f" - {error}")
        return 1
    print(f"Repository validation passed ({len(list(ROOT.rglob('*')))} entries checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
