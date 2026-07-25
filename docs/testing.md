# Testing Strategy

## Local verification

```bash
python -m pip install -r requirements-dev.txt
python scripts/check_repository.py
ruff check app tests scripts
pytest --cov=app --cov-report=term-missing
```

## Test layers

- **Domain tests:** slug rules, URL safety, UTM handling and user-agent parsing.
- **Security tests:** scrypt password hashing, JWT type enforcement and protected-link tokens.
- **Integration tests:** registration, refresh rotation, CRUD, campaigns, redirect behavior, QR generation, CSV and analytics.
- **Realtime test:** an authenticated WebSocket receives a processed click event.
- **CI service test:** PostgreSQL and Redis are started as GitHub Actions service containers.
- **Container test:** the Docker image is built on each pull request.

## Performance test

Install k6 and run:

```bash
BASE_URL=http://localhost:8000 SLUG=portfolio k6 run performance/redirect.js
```

The checked-in thresholds are deliberately conservative. Publish measured numbers only after running the test on known hardware and recording the environment.
