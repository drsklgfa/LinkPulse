from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RequestContext, get_context
from app.models import AuditLog, Campaign, ShortLink
from app.schemas import CampaignCreate, CampaignResponse, CampaignUpdate


router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])


def serialize_campaign(db: Session, campaign: Campaign) -> CampaignResponse:
    link_count, click_count = db.execute(
        select(func.count(ShortLink.id), func.coalesce(func.sum(ShortLink.click_count), 0)).where(
            ShortLink.campaign_id == campaign.id,
            ShortLink.deleted_at.is_(None),
        )
    ).one()
    return CampaignResponse(
        id=campaign.id,
        workspace_id=campaign.workspace_id,
        name=campaign.name,
        description=campaign.description,
        color=campaign.color,
        starts_at=campaign.starts_at,
        ends_at=campaign.ends_at,
        link_count=int(link_count or 0),
        click_count=int(click_count or 0),
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )


@router.get("", response_model=list[CampaignResponse])
def index(context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> list[CampaignResponse]:
    campaigns = db.scalars(select(Campaign).where(Campaign.workspace_id == context.workspace.id).order_by(Campaign.created_at.desc())).all()
    return [serialize_campaign(db, campaign) for campaign in campaigns]


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
def create(payload: CampaignCreate, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> CampaignResponse:
    if payload.ends_at and payload.starts_at and payload.ends_at <= payload.starts_at:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Campaign end must be after its start")
    campaign = Campaign(
        workspace_id=context.workspace.id,
        name=payload.name.strip(),
        description=payload.description,
        color=payload.color,
        starts_at=payload.starts_at.replace(tzinfo=None) if payload.starts_at else None,
        ends_at=payload.ends_at.replace(tzinfo=None) if payload.ends_at else None,
    )
    db.add(campaign)
    db.add(AuditLog(workspace_id=context.workspace.id, user_id=context.user.id, action="campaign.created", entity_type="campaign", entity_id=campaign.id))
    try:
        db.commit()
        db.refresh(campaign)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Campaign name is already in use") from exc
    return serialize_campaign(db, campaign)


def owned_campaign(db: Session, campaign_id: str, workspace_id: str) -> Campaign:
    campaign = db.scalar(select(Campaign).where(Campaign.id == campaign_id, Campaign.workspace_id == workspace_id))
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")
    return campaign


@router.patch("/{campaign_id}", response_model=CampaignResponse)
def update(
    campaign_id: str,
    payload: CampaignUpdate,
    context: RequestContext = Depends(get_context),
    db: Session = Depends(get_db),
) -> CampaignResponse:
    campaign = owned_campaign(db, campaign_id, context.workspace.id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if field in {"starts_at", "ends_at"} and value:
            value = value.replace(tzinfo=None)
        setattr(campaign, field, value)
    db.commit()
    db.refresh(campaign)
    return serialize_campaign(db, campaign)


@router.delete("/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(campaign_id: str, context: RequestContext = Depends(get_context), db: Session = Depends(get_db)) -> Response:
    campaign = owned_campaign(db, campaign_id, context.workspace.id)
    for link in db.scalars(select(ShortLink).where(ShortLink.campaign_id == campaign.id)).all():
        link.campaign_id = None
    db.delete(campaign)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
