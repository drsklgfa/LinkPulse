# Security Design

## Implemented controls

- Scrypt password hashing with a random salt.
- Short-lived access tokens and rotating, revocable refresh sessions.
- Workspace-level authorization on management endpoints.
- Strict HTTP/HTTPS destination validation.
- Local, private and reserved IP destinations blocked by default.
- Password-protected links with signed, short-lived HTTP-only cookies.
- HMAC visitor and IP hashes instead of raw IP persistence.
- Security response headers and no-store redirect responses.
- CodeQL, Dependabot and secret-free configuration examples.

## Threats intentionally addressed

- Alias takeover through unique constraints and reserved aliases.
- Refresh token replay through session rotation.
- Cross-workspace object access through scoped queries.
- Dangerous URL schemes such as `javascript:` and `data:`.
- Analytics blocking the redirect path through asynchronous processing.

## Known production considerations

A public shortening service also needs abuse reporting, malware/phishing feeds, account verification, retention rules and operational moderation. Those are product operations rather than hidden assumptions and are documented as expansion points.

Report security issues privately using the process in `SECURITY.md`.
