from __future__ import annotations

from io import BytesIO

import qrcode
import qrcode.image.svg
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_context
from app.schemas import LinkCreate, LinkResponse, LinkUpdate, PaginatedLinks
from app.models import utcnow
from app.security import stable_hash
from app.services.click_service import process_click_inline
from app.services.link_service import create_link, delete_link, get_owned_link, list_links, serialize_link, update_link


router = APIRouter(prefix="/api/links", tags=["Links"])


@router.get("", response_model=PaginatedLinks)
def index(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    q: str | None = Query(default=None, max_length=200),
    state_filter: str | None = Query(default=None, alias="state"),
    campaign_id: str | None = None,
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> PaginatedLinks:
    return list_links(db, context.workspace.id, page, size, q, state_filter, campaign_id)


@router.post("", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
def create(payload: LinkCreate, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> LinkResponse:
    return create_link(db, context.workspace.id, context.user.id, payload)


@router.get("/{link_id}", response_model=LinkResponse)
def detail(link_id: str, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> LinkResponse:
    return serialize_link(get_owned_link(db, link_id, context.workspace.id))


@router.patch("/{link_id}", response_model=LinkResponse)
def update(
    link_id: str,
    payload: LinkUpdate,
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> LinkResponse:
    link = get_owned_link(db, link_id, context.workspace.id)
    return update_link(db, link, context.user.id, payload)


@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(link_id: str, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> Response:
    link = get_owned_link(db, link_id, context.workspace.id)
    delete_link(db, link, context.user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{link_id}/simulate")
async def simulate_click(link_id: str, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> dict[str, object]:
    link = get_owned_link(db, link_id, context.workspace.id)
    marker = f"simulation:{link.id}:{utcnow().isoformat()}"
    event = await process_click_inline(db, {
        "link_id": link.id,
        "visitor_hash": stable_hash(marker, "visitor"),
        "ip_hash": stable_hash("127.0.0.1", "ip"),
        "referrer": "portfolio-demo",
        "country": "Brazil",
        "region": "São Paulo",
        "city": "Franca",
        "device": "Desktop",
        "browser": "Portfolio Demo",
        "os": "Web",
        "user_agent": "LinkPulse simulated event",
        "latency_ms": 4.2,
        "occurred_at": utcnow().isoformat(),
    })
    return {"status": "processed", "event": event}


@router.get("/{link_id}/qr.svg")
def qr_code(link_id: str, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> Response:
    link = serialize_link(get_owned_link(db, link_id, context.workspace.id))
    image = qrcode.make(link.short_url, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    output = BytesIO()
    image.save(output)
    return Response(
        content=output.getvalue(),
        media_type="image/svg+xml",
        headers={"Content-Disposition": f'inline; filename="{link.slug}-qr.svg"'},
    )
