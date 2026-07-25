from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ClickEvent, ShortLink, utcnow
from app.schemas import AnalyticsSeriesPoint, DashboardSummary, DimensionPoint, LinkAnalytics, RecentEvent
from app.services.link_service import serialize_link


def _dimension(values: list[str], limit: int = 6) -> list[DimensionPoint]:
    counts = Counter(value or "Unknown" for value in values)
    total = sum(counts.values()) or 1
    return [
        DimensionPoint(name=name, value=value, percentage=round(value * 100 / total, 1))
        for name, value in counts.most_common(limit)
    ]


def _recent(events: list[ClickEvent], link_lookup: dict[str, ShortLink]) -> list[RecentEvent]:
    result: list[RecentEvent] = []
    for event in events:
        link = link_lookup.get(event.link_id)
        if not link:
            continue
        result.append(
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
        )
    return result


def build_summary(db: Session, workspace_id: str, days: int = 30, link_id: str | None = None) -> DashboardSummary:
    days = max(1, min(days, 365))
    now = utcnow()
    since = now - timedelta(days=days)
    previous_since = since - timedelta(days=days)
    link_filters = [ShortLink.workspace_id == workspace_id, ShortLink.deleted_at.is_(None)]
    if link_id:
        link_filters.append(ShortLink.id == link_id)
    links = db.scalars(select(ShortLink).where(*link_filters)).all()
    link_ids = [link.id for link in links]
    if not link_ids:
        return DashboardSummary(
            period_days=days,
            totals={"clicks": 0, "unique": 0, "links": 0, "active_links": 0, "ctr": 0.0},
            comparison={"clicks": 0.0, "unique": 0.0},
            series=[], top_links=[], devices=[], browsers=[], countries=[], referrers=[], recent_events=[],
        )
    events = db.scalars(
        select(ClickEvent).where(ClickEvent.link_id.in_(link_ids), ClickEvent.occurred_at >= since).order_by(ClickEvent.occurred_at.asc())
    ).all()
    previous_events = db.scalars(
        select(ClickEvent).where(
            ClickEvent.link_id.in_(link_ids),
            ClickEvent.occurred_at >= previous_since,
            ClickEvent.occurred_at < since,
        )
    ).all()
    grouped: dict[str, dict[str, Any]] = defaultdict(lambda: {"clicks": 0, "visitors": set()})
    for event in events:
        label = event.occurred_at.strftime("%Y-%m-%d")
        grouped[label]["clicks"] += 1
        grouped[label]["visitors"].add(event.visitor_hash)
    series: list[AnalyticsSeriesPoint] = []
    for offset in range(days - 1, -1, -1):
        label = (now - timedelta(days=offset)).strftime("%Y-%m-%d")
        point = grouped.get(label, {"clicks": 0, "visitors": set()})
        series.append(AnalyticsSeriesPoint(label=label, clicks=point["clicks"], unique=len(point["visitors"])))
    click_counts = Counter(event.link_id for event in events)
    unique_by_link: dict[str, set[str]] = defaultdict(set)
    for event in events:
        unique_by_link[event.link_id].add(event.visitor_hash)
    top_links = [
        {
            "id": link.id,
            "title": link.title,
            "slug": link.slug,
            "clicks": click_counts.get(link.id, 0),
            "unique": len(unique_by_link.get(link.id, set())),
        }
        for link in sorted(links, key=lambda item: click_counts.get(item.id, 0), reverse=True)[:8]
    ]
    recent_events = list(reversed(events[-20:]))
    lookup = {link.id: link for link in links}
    current_unique = len({event.visitor_hash for event in events})
    previous_unique = len({event.visitor_hash for event in previous_events})

    def change(current: int, previous: int) -> float:
        if previous == 0:
            return 100.0 if current > 0 else 0.0
        return round((current - previous) * 100 / previous, 1)

    return DashboardSummary(
        period_days=days,
        totals={
            "clicks": len(events),
            "unique": current_unique,
            "links": len(links),
            "active_links": sum(1 for link in links if link.is_active and not link.is_archived),
            "ctr": round(current_unique * 100 / len(events), 1) if events else 0.0,
        },
        comparison={"clicks": change(len(events), len(previous_events)), "unique": change(current_unique, previous_unique)},
        series=series,
        top_links=top_links,
        devices=_dimension([event.device for event in events]),
        browsers=_dimension([event.browser for event in events]),
        countries=_dimension([event.country for event in events]),
        referrers=_dimension([event.referrer for event in events]),
        recent_events=_recent(recent_events, lookup),
    )


def build_link_analytics(db: Session, workspace_id: str, link: ShortLink, days: int = 30) -> LinkAnalytics:
    summary = build_summary(db, workspace_id, days, link.id)
    return LinkAnalytics(**summary.model_dump(), link=serialize_link(link))
