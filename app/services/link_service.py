from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.cache import get_cache
from app.config import get_settings
from app.domain import apply_utm, generate_slug, link_state, normalize_slug, validate_destination_url
from app.models import AuditLog, Campaign, ShortLink, utcnow
from app.schemas import LinkCreate, LinkResponse, LinkUpdate, PaginatedLinks
from app.security import hash_password


def serialize_link(link: ShortLink) -> LinkResponse:
    settings = get_settings()
    state = link_state(
        link.is_active,
        link.is_archived,
        link.deleted_at,
        link.expires_at,
        link.max_clicks,
        link.click_count,
    )
    return LinkResponse(
        id=link.id,
        workspace_id=link.workspace_id,
        campaign_id=link.campaign_id,
        title=link.title,
        slug=link.slug,
        destination_url=link.destination_url,
        description=link.description,
        tags=link.tags or [],
        utm=link.utm or {},
        is_active=link.is_active,
        is_archived=link.is_archived,
        expires_at=link.expires_at,
        max_clicks=link.max_clicks,
        redirect_type=link.redirect_type,
        click_count=link.click_count,
        unique_count=link.unique_count,
        state=state,
        short_url=f"{settings.public_base_url.rstrip('/')}/r/{link.slug}",
        password_protected=bool(link.password_hash),
        created_at=link.created_at,
        updated_at=link.updated_at,
    )


def _ensure_campaign(db: Session, campaign_id: str | None, workspace_id: str) -> None:
    if not campaign_id:
        return
    campaign = db.get(Campaign, campaign_id)
    if not campaign or campaign.workspace_id != workspace_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")


def _unique_slug(db: Session, requested: str | None = None) -> str:
    if requested:
        slug = normalize_slug(requested)
        if db.scalar(select(ShortLink.id).where(ShortLink.slug == slug, ShortLink.deleted_at.is_(None))):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slug is already in use")
        return slug
    for _ in range(20):
        slug = generate_slug()
        if not db.scalar(select(ShortLink.id).where(ShortLink.slug == slug)):
            return slug
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Could not generate a unique slug")


def create_link(db: Session, workspace_id: str, user_id: str, payload: LinkCreate) -> LinkResponse:
    _ensure_campaign(db, payload.campaign_id, workspace_id)
    destination = validate_destination_url(payload.destination_url)
    if payload.expires_at and payload.expires_at.replace(tzinfo=None) <= utcnow():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Expiration must be in the future")
    link = ShortLink(
        workspace_id=workspace_id,
        campaign_id=payload.campaign_id,
        title=payload.title.strip(),
        slug=_unique_slug(db, payload.slug),
        destination_url=destination,
        description=payload.description.strip() if payload.description else None,
        tags=payload.tags,
        utm=payload.utm.cleaned() if payload.utm else {},
        expires_at=payload.expires_at.replace(tzinfo=None) if payload.expires_at else None,
        max_clicks=payload.max_clicks,
        password_hash=hash_password(payload.password) if payload.password else None,
        redirect_type=payload.redirect_type,
    )
    db.add(link)
    db.add(AuditLog(workspace_id=workspace_id, user_id=user_id, action="link.created", entity_type="link", entity_id=link.id))
    try:
        db.commit()
        db.refresh(link)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slug is already in use") from exc
    return serialize_link(link)


def list_links(
    db: Session,
    workspace_id: str,
    page: int = 1,
    size: int = 20,
    q: str | None = None,
    state_filter: str | None = None,
    campaign_id: str | None = None,
) -> PaginatedLinks:
    filters: list[Any] = [ShortLink.workspace_id == workspace_id, ShortLink.deleted_at.is_(None)]
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(or_(ShortLink.title.ilike(pattern), ShortLink.slug.ilike(pattern), ShortLink.destination_url.ilike(pattern)))
    if campaign_id:
        filters.append(ShortLink.campaign_id == campaign_id)
    if state_filter == "active":
        filters.extend([ShortLink.is_active.is_(True), ShortLink.is_archived.is_(False)])
    elif state_filter == "paused":
        filters.append(ShortLink.is_active.is_(False))
    elif state_filter == "archived":
        filters.append(ShortLink.is_archived.is_(True))
    total = db.scalar(select(func.count(ShortLink.id)).where(*filters)) or 0
    items = db.scalars(
        select(ShortLink)
        .where(*filters)
        .order_by(ShortLink.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return PaginatedLinks(
        items=[serialize_link(item) for item in items],
        total=total,
        page=page,
        size=size,
        pages=max(1, math.ceil(total / size)),
    )


def get_owned_link(db: Session, link_id: str, workspace_id: str) -> ShortLink:
    link = db.scalar(select(ShortLink).where(ShortLink.id == link_id, ShortLink.workspace_id == workspace_id, ShortLink.deleted_at.is_(None)))
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")
    return link


def update_link(db: Session, link: ShortLink, user_id: str, payload: LinkUpdate) -> LinkResponse:
    data = payload.model_dump(exclude_unset=True)
    if "destination_url" in data and data["destination_url"] is not None:
        link.destination_url = validate_destination_url(data["destination_url"])
    for field in ("title", "description", "expires_at", "max_clicks", "redirect_type", "is_active", "is_archived"):
        if field in data:
            value = data[field]
            if field == "expires_at" and value:
                value = value.replace(tzinfo=None)
            setattr(link, field, value)
    if "tags" in data and data["tags"] is not None:
        link.tags = list(dict.fromkeys(tag.strip().lower()[:40] for tag in data["tags"] if tag.strip()))[:20]
    if "campaign_id" in data:
        _ensure_campaign(db, data["campaign_id"], link.workspace_id)
        link.campaign_id = data["campaign_id"]
    if "utm" in data and payload.utm is not None:
        link.utm = payload.utm.cleaned()
    if payload.clear_password:
        link.password_hash = None
    elif "password" in data and data["password"]:
        link.password_hash = hash_password(data["password"])
    link.updated_at = utcnow()
    db.add(AuditLog(workspace_id=link.workspace_id, user_id=user_id, action="link.updated", entity_type="link", entity_id=link.id))
    db.commit()
    db.refresh(link)
    get_cache().delete(f"link:{link.slug}")
    return serialize_link(link)


def delete_link(db: Session, link: ShortLink, user_id: str) -> None:
    link.deleted_at = utcnow()
    link.is_active = False
    db.add(AuditLog(workspace_id=link.workspace_id, user_id=user_id, action="link.deleted", entity_type="link", entity_id=link.id))
    db.commit()
    get_cache().delete(f"link:{link.slug}")


def resolve_link(db: Session, slug: str) -> dict[str, Any] | None:
    cache = get_cache()
    cache_key = f"link:{slug}"
    cached = cache.get_json(cache_key)
    if cached:
        return cached
    link = db.scalar(select(ShortLink).where(ShortLink.slug == slug, ShortLink.deleted_at.is_(None)))
    if not link:
        return None
    response = serialize_link(link)
    payload = response.model_dump(mode="json")
    payload["password_hash"] = link.password_hash
    payload["resolved_destination"] = apply_utm(link.destination_url, link.utm or {})
    cache.set_json(cache_key, payload, get_settings().cache_ttl_seconds)
    return payload
