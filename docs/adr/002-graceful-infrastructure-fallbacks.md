# ADR 002 — Infrastructure fallbacks

**Status:** Accepted

## Decision

Redis is the preferred cache, queue and event bus. If Redis is not configured, the application uses an in-memory cache and durable database queue. SQLite is the zero-configuration database; PostgreSQL is the full Docker profile.

## Rationale

A portfolio repository should be effortless to inspect and still demonstrate production architecture. Explicit fallbacks make the project runnable in constrained environments without pretending that all deployment profiles are equivalent.
