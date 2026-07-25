# Validation Report — v1.0.0

Validated on Python 3.13.5 and Node.js 22.16.0.

## Confirmed locally

- Repository structure and required-file validation: **passed**.
- Python compilation: **passed**.
- JavaScript syntax check: **passed**.
- HTML parsing: **passed**.
- Alembic migration `upgrade → downgrade → upgrade`: **passed**.
- SQLite smoke flow: **passed**.
- Automated tests: **12 passed**.
- Application coverage: **83%**.

## Covered flows

Authentication, token rotation, workspace access, link CRUD, duplicate aliases, UTM redirects, protected links, QR SVG, campaigns, CSV export, analytics aggregation, static delivery and authenticated WebSocket events.

## CI-only checks

The included GitHub Actions workflow installs the complete dependency set and validates PostgreSQL, Redis and the Docker image. Docker was not available in the artifact-generation container, so those checks are explicitly delegated to CI rather than reported as locally executed.
