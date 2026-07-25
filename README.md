<div align="center">

# ◈ LinkPulse Studio

### Real-time URL intelligence, built as a complete portfolio product.

A polished URL shortener with live analytics, Redis caching, background processing, WebSockets, campaigns, QR codes, privacy-aware event tracking, Docker and GitHub Pages demo mode.

[![CI](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/ci.yml)
[![CodeQL](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/codeql.yml/badge.svg)](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/codeql.yml)
[![Pages](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/pages.yml/badge.svg)](https://github.com/drsklgfa/linkpulse-studio/actions/workflows/pages.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.128-009688)
![License](https://img.shields.io/badge/license-MIT-22c55e)

**[Live GitHub Pages demo](https://drsklgfa.github.io/linkpulse-studio/)** · **[API documentation](http://localhost:8000/docs)** · **[Architecture](docs/architecture.md)** · **[Deployment](docs/deployment.md)**

</div>

![LinkPulse dashboard preview](docs/images/dashboard-dark.png)

## Why this project stands out

LinkPulse Studio combines the two classic “differentiated portfolio project” paths into one coherent product:

- **Performance and analytics:** short-link resolution, read-through cache, asynchronous click ingestion and analytical dashboards.
- **Real-time engineering:** authenticated WebSockets update the interface without refreshing the page.

It is intentionally designed for two audiences:

1. **Portfolio reviewer:** opens a zero-backend demonstration on GitHub Pages.
2. **Developer or future operator:** starts the real system with Docker and gets PostgreSQL, Redis, API and worker.

## Product highlights

- Custom and automatically generated short URLs.
- Expiration, click limits, pause/archive state and password protection.
- Campaigns, tags and UTM enrichment.
- Daily click and unique-visitor series.
- Referrer, device, browser and country breakdowns.
- Live click feed over authenticated WebSockets.
- QR Code SVG generation and CSV export.
- Multi-workspace authentication with rotating refresh tokens.
- Privacy-aware HMAC visitor identifiers; raw IP addresses are not stored.
- Interactive OpenAPI documentation.
- Responsive dark/light dashboard in Portuguese.
- Deterministic demo account and sample data.

## Architecture

```mermaid
flowchart LR
    UI[GitHub Pages / Browser SPA] -->|REST + WebSocket| API[FastAPI]
    Visitor -->|/r/slug| API
    API --> Cache[(Redis cache)]
    API --> DB[(PostgreSQL)]
    API --> Queue[Redis queue]
    Queue --> Worker[Background worker]
    Worker --> DB
    Worker -->|Pub/Sub| Cache
    Cache -->|Live event| API
    API --> UI
```

The full profile uses PostgreSQL and Redis. A zero-configuration profile uses SQLite, memory cache and a durable database queue. The same codebase supports both without fake interfaces.

## Run the complete system

### Docker Compose — recommended

```bash
cp .env.example .env
python scripts/generate_secrets.py
# Copy the generated values into .env
docker compose up --build
```

Open `http://localhost:8000`.

Demo login:

```text
Email: demo@linkpulse.local
Password: Demo123!
```

The credentials are development defaults only and can be changed through environment variables.

### One-container lite mode

```bash
docker compose -f compose.sqlite.yml up --build
```

### Local Python mode

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
python scripts/migrate.py
uvicorn app.main:app --reload
```

Run the worker in a second terminal when `PROCESS_JOBS_INLINE=false`:

```bash
python -m app.worker
```

## GitHub Pages portfolio demo

The Pages workflow publishes only the static dashboard and forces demo mode. It needs no API, database, domain or paid account.

```text
Push to main → CI validates → Pages publishes app/static → reviewer explores the product
```

Demo data is stored in `localStorage`, so link creation and simulated live events remain interactive.

## Verified quality

The repository contains automated coverage for:

- account creation, login and refresh-token rotation;
- workspace authorization;
- link CRUD and duplicate aliases;
- redirect rules, UTM application and protected links;
- QR Code and CSV generation;
- campaigns and analytics aggregation;
- authenticated WebSocket delivery;
- static dashboard and health endpoints.

Run everything:

```bash
python scripts/check_repository.py
pytest --cov=app --cov-report=term-missing
```

CI also starts real PostgreSQL and Redis service containers and builds the Docker image.

## Repository map

```text
app/
├── api/              REST, redirect and WebSocket routes
├── services/         authentication, links, analytics and click processing
├── static/           GitHub Pages + full-stack dashboard
├── models.py         relational domain model
├── cache.py          Redis / memory read-through cache
├── queueing.py       Redis / durable database queue
├── worker.py         background event processor
└── main.py           application composition

migrations/           Alembic migration history
tests/                unit, integration and realtime tests
performance/          k6 redirect load scenario
docs/                 architecture, API, security and deployment guides
.github/workflows/     CI, Pages, CodeQL and releases
```

## Engineering decisions

- **FastAPI + native SPA:** one frontend works on GitHub Pages and in the real deployment with no build-chain risk.
- **Redis with explicit fallbacks:** the architecture is production-oriented but still reviewable offline.
- **Asynchronous click path:** analytics work does not need to delay the visitor redirect.
- **SQLite and PostgreSQL:** zero-config onboarding plus a realistic production database.
- **Privacy by design:** HMAC identifiers provide approximate uniqueness without retaining raw IP addresses.

See the [Architecture Decision Records](docs/adr/) for the rationale.

## Documentation

- [Architecture](docs/architecture.md)
- [API overview](docs/api.md)
- [Deployment guide](docs/deployment.md)
- [Security design](docs/security.md)
- [Testing strategy](docs/testing.md)
- [Portfolio readiness checklist](docs/portfolio-checklist.md)

## Roadmap beyond v1.0

The core portfolio product is complete. Commercial expansion could add custom domains, team invitations, subscription plans, malware intelligence, webhook integrations, retention controls, high-volume rollups and distributed rate limiting.

## License

MIT — see [LICENSE](LICENSE).
