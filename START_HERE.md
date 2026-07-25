# Start Here — LinkPulse Studio v1.0.0

## Fastest visual review

Open `app/static/index.html` directly or serve it:

```bash
python -m http.server 8080 --directory app/static
```

Then visit `http://localhost:8080/?demo=1`.

## Fastest real execution

```bash
docker compose -f compose.sqlite.yml up --build
```

Open `http://localhost:8000` and use:

- `demo@linkpulse.local`
- `Demo123!`

## Full architecture

```bash
cp .env.example .env
python scripts/generate_secrets.py
docker compose up --build
```

This starts PostgreSQL, Redis, API and worker.

## Before pushing to GitHub

```bash
python scripts/check_repository.py
pytest
```

Then create the repository, push `main`, and enable **Settings → Pages → GitHub Actions**.
