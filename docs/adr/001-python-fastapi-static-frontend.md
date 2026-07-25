# ADR 001 — FastAPI with a dependency-light static frontend

**Status:** Accepted

## Context

The portfolio demonstration must run on GitHub Pages, while the same repository must support a real API, WebSockets and background processing. A large frontend build chain would add installation risk without improving the core technical story.

## Decision

Use FastAPI for REST/WebSocket delivery and a native HTML/CSS/JavaScript SPA for the UI. The frontend selects demo or API mode at runtime.

## Consequences

- The demonstration deploys as static files with no build step.
- The full product serves the exact same assets.
- Reviewers can understand the code without framework-specific indirection.
- Advanced frontend teams could replace the SPA later without changing the API contract.
