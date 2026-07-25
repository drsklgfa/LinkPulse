# API Overview

Interactive OpenAPI documentation is available at `/docs` whenever the API is running.

## Authentication

```http
POST /api/auth/register
POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
GET  /api/auth/me
```

Use `Authorization: Bearer <access_token>` for protected routes.

## Links and campaigns

```http
GET    /api/links
POST   /api/links
GET    /api/links/{id}
PATCH  /api/links/{id}
DELETE /api/links/{id}
GET    /api/links/{id}/qr.svg
POST   /api/links/{id}/simulate

GET    /api/campaigns
POST   /api/campaigns
PATCH  /api/campaigns/{id}
DELETE /api/campaigns/{id}
```

## Analytics

```http
GET /api/analytics/dashboard?days=30
GET /api/analytics/links/{id}?days=30
GET /api/analytics/events
GET /api/analytics/export.csv
```

## Public and realtime

```http
GET /r/{slug}
WS  /ws/analytics?token=<access_token>
```

WebSocket messages use an envelope:

```json
{
  "type": "click.recorded",
  "workspace_id": "...",
  "data": {
    "slug": "portfolio",
    "country": "Brazil",
    "device": "Mobile",
    "is_unique": true
  }
}
```
