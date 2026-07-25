# Architecture

LinkPulse Studio is split into four independently understandable layers while remaining easy to run as a single repository.

```mermaid
flowchart LR
    B[Browser / GitHub Pages] -->|REST + WebSocket| API[FastAPI application]
    V[Visitor] -->|GET /r/slug| API
    API -->|read-through cache| R[(Redis)]
    API -->|persistent data| DB[(PostgreSQL or SQLite)]
    API -->|click job| Q[Redis list or DB queue]
    Q --> W[Background worker]
    W --> DB
    W -->|publish event| R
    R -->|Pub/Sub| API
    API -->|live click| B
```

## Redirect hot path

1. Resolve the slug from Redis or the in-memory fallback.
2. Validate active, expiration and click-limit rules.
3. Apply safe UTM parameters.
4. Redirect immediately.
5. Send privacy-preserving click metadata to the queue.
6. Let the worker persist and aggregate the event.
7. Broadcast the result through Redis Pub/Sub and authenticated WebSockets.

## Graceful degradation

The project intentionally supports two execution profiles:

- **Full profile:** PostgreSQL + Redis + separate API and worker.
- **Lite profile:** SQLite + memory cache + durable database queue or inline processing.

This makes the repository easy to review while preserving a production-oriented path.

## Data model

- `users`, `refresh_sessions`: identity and token rotation.
- `workspaces`, `memberships`: multi-tenant ownership boundary.
- `links`, `campaigns`: short links and marketing grouping.
- `click_events`: append-oriented analytics data.
- `jobs`: durable queue fallback.
- `audit_logs`, `api_keys`: operational and extension foundations.

## Security boundaries

Every management query is constrained by the authenticated workspace. Public redirects expose only the destination behavior and never return private link metadata. Visitor identifiers are HMAC hashes, not raw IP addresses.
