from __future__ import annotations

from datetime import timedelta
from random import Random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Campaign, ClickEvent, Membership, ShortLink, User, Workspace, utcnow
from app.security import hash_password, stable_hash


random = Random(42)


def ensure_seed(db: Session) -> None:
    settings = get_settings()
    if not settings.demo_seed_enabled:
        return
    demo = db.scalar(select(User).where(User.email == settings.demo_email.lower()))
    if not demo:
        demo = User(name="Portfolio Reviewer", email=settings.demo_email.lower(), password_hash=hash_password(settings.demo_password), role="member")
        db.add(demo)
        db.flush()
        workspace = Workspace(name="LinkPulse Demo", slug="linkpulse-demo", owner_id=demo.id)
        db.add(workspace)
        db.flush()
        db.add(Membership(user_id=demo.id, workspace_id=workspace.id, role="owner"))
        campaign = Campaign(workspace_id=workspace.id, name="Portfolio Launch", description="Seeded campaign used by the public demonstration.", color="#8b5cf6")
        db.add(campaign)
        db.flush()
        links = [
            ShortLink(workspace_id=workspace.id, campaign_id=campaign.id, title="Developer Portfolio", slug="portfolio", destination_url="https://github.com/", tags=["portfolio", "github"]),
            ShortLink(workspace_id=workspace.id, campaign_id=campaign.id, title="Product Documentation", slug="docs-demo", destination_url="https://fastapi.tiangolo.com/", tags=["docs"]),
            ShortLink(workspace_id=workspace.id, title="Architecture Article", slug="architecture", destination_url="https://github.com/", tags=["engineering"]),
            ShortLink(workspace_id=workspace.id, title="Newsletter Campaign", slug="newsletter", destination_url="https://example.com/", tags=["marketing"]),
        ]
        db.add_all(links)
        db.flush()
        now = utcnow()
        devices = ["Desktop", "Mobile", "Mobile", "Desktop", "Tablet"]
        browsers = ["Chrome", "Chrome", "Safari", "Firefox", "Edge"]
        countries = ["Brazil", "Brazil", "United States", "Portugal", "Germany"]
        referrers = ["Direct", "github.com", "linkedin.com", "google.com", "Direct"]
        for index in range(84):
            link = links[index % len(links)]
            visitor = stable_hash(f"seed-visitor-{index % 37}", "visitor")
            event = ClickEvent(
                link_id=link.id,
                workspace_id=workspace.id,
                visitor_hash=visitor,
                ip_hash=stable_hash(f"seed-ip-{index % 37}", "ip"),
                referrer=referrers[index % len(referrers)],
                country=countries[index % len(countries)],
                region="Seed region",
                city="Seed city",
                device=devices[index % len(devices)],
                browser=browsers[index % len(browsers)],
                os="Windows" if index % 2 == 0 else "Android",
                user_agent="LinkPulse Seed Agent",
                latency_ms=round(2.5 + random.random() * 14, 3),
                is_unique=index < 37,
                occurred_at=now - timedelta(hours=index * 7),
            )
            db.add(event)
            link.click_count += 1
            if event.is_unique:
                link.unique_count += 1
        db.commit()

    admin = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
    if not admin:
        admin = User(name="LinkPulse Administrator", email=settings.admin_email.lower(), password_hash=hash_password(settings.admin_password), role="admin")
        db.add(admin)
        db.flush()
        workspace = Workspace(name="Administration", slug="administration", owner_id=admin.id)
        db.add(workspace)
        db.flush()
        db.add(Membership(user_id=admin.id, workspace_id=workspace.id, role="owner"))
        db.commit()
