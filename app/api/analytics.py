from __future__ import annotations

import csv
from io import StringIO

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_context
from app.models import ClickEvent, ShortLink
from app.schemas import DashboardSummary, LinkAnalytics, RecentEvent
from app.services.analytics_service import build_link_analytics, build_summary
from app.services.link_service import get_owned_link


router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardSummary)
def dashboard(
    days: int = Query(default=30, ge=1, le=365),
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    return build_summary(db, context.workspace.id, days)


@router.get("/links/{link_id}", response_model=LinkAnalytics)
def link_analytics(
    link_id: str,
    days: int = Query(default=30, ge=1, le=365),
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> LinkAnalytics:
    link = get_owned_link(db, link_id, context.workspace.id)
    return build_link_analytics(db, context.workspace.id, link, days)


@router.get("/events", response_model=list[RecentEvent])
def events(
    limit: int = Query(default=50, ge=1, le=200),
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> list[RecentEvent]:
    rows = db.execute(
        select(ClickEvent, ShortLink)
        .join(ShortLink, ShortLink.id == ClickEvent.link_id)
        .where(ClickEvent.workspace_id == context.workspace.id)
        .order_by(ClickEvent.occurred_at.desc())
        .limit(limit)
    ).all()
    return [
        RecentEvent(
            id=event.id,
            link_id=event.link_id,
            link_title=link.title,
            slug=link.slug,
            referrer=event.referrer,
            country=event.country,
            device=event.device,
            browser=event.browser,
            is_unique=event.is_unique,
            occurred_at=event.occurred_at,
        )
        for event, link in rows
    ]


@router.get("/export.csv")
def export_csv(context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> Response:
    rows = db.execute(
        select(ClickEvent, ShortLink)
        .join(ShortLink, ShortLink.id == ClickEvent.link_id)
        .where(ClickEvent.workspace_id == context.workspace.id)
        .order_by(ClickEvent.occurred_at.desc())
    ).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["occurred_at", "link", "slug", "unique", "referrer", "country", "region", "city", "device", "browser", "os", "latency_ms"])
    for event, link in rows:
        writer.writerow([
            event.occurred_at.isoformat(), link.title, link.slug, event.is_unique, event.referrer,
            event.country, event.region, event.city, event.device, event.browser, event.os, event.latency_ms,
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=linkpulse-analytics.csv"},
    )
