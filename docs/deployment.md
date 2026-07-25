# Deployment Guide

## GitHub-only portfolio mode

The `pages.yml` workflow copies `app/static` to GitHub Pages and forces `demoMode: true`. No server, database or paid service is required.

1. Push the repository to GitHub.
2. Open **Settings → Pages**.
3. Select **GitHub Actions** as the source.
4. Run the **GitHub Pages Demo** workflow or push to `main`.

## Full Docker profile

```bash
cp .env.example .env
python scripts/generate_secrets.py
# Copy generated values into .env
docker compose up --build
```

Services:

- `api`: FastAPI, static dashboard and WebSocket endpoint.
- `worker`: background click processor.
- `postgres`: persistent relational database.
- `redis`: cache, queue and realtime event bus.

Open `http://localhost:8000` and sign in with the configured demo account.

## Lite Docker profile

```bash
docker compose -f compose.sqlite.yml up --build
```

This profile runs one container and persists SQLite in a named volume. It is convenient for demonstrations and low-traffic deployments.

## Generic platform settings

Create two services from the same repository:

| Service | Command |
|---|---|
| API | `python scripts/migrate.py && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Worker | `python scripts/migrate.py && python -m app.worker` |

Attach PostgreSQL and Redis, then set `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, `PUBLIC_BASE_URL` and `CORS_ORIGINS`.

## Production checklist

- Replace every default credential.
- Use HTTPS and set the correct public URL.
- Restrict CORS to trusted origins.
- Enable database backups.
- Configure Redis persistence or a managed Redis service.
- Run migrations before starting application replicas.
- Keep `ALLOW_PRIVATE_TARGETS=false`.
- Review logs and failed jobs.
