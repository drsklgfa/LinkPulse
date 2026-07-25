from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterRequest(ApiModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    workspace_name: str = Field(default="My Workspace", min_length=2, max_length=120)


class LoginRequest(ApiModel):
    email: EmailStr
    password: str


class RefreshRequest(ApiModel):
    refresh_token: str


class TokenResponse(ApiModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    access_expires_at: datetime
    refresh_expires_at: datetime


class UserResponse(ApiModel):
    id: str
    email: EmailStr
    name: str
    role: str
    is_active: bool
    created_at: datetime


class WorkspaceResponse(ApiModel):
    id: str
    name: str
    slug: str
    role: str = "owner"


class MeResponse(ApiModel):
    user: UserResponse
    workspaces: list[WorkspaceResponse]


class UTMFields(ApiModel):
    utm_source: str | None = Field(default=None, max_length=120)
    utm_medium: str | None = Field(default=None, max_length=120)
    utm_campaign: str | None = Field(default=None, max_length=120)
    utm_term: str | None = Field(default=None, max_length=120)
    utm_content: str | None = Field(default=None, max_length=120)

    def cleaned(self) -> dict[str, str]:
        return {key: value for key, value in self.model_dump().items() if value}


class LinkCreate(ApiModel):
    title: str = Field(min_length=2, max_length=160)
    destination_url: str = Field(min_length=10, max_length=4096)
    slug: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=1000)
    tags: list[str] = Field(default_factory=list, max_length=20)
    campaign_id: str | None = None
    expires_at: datetime | None = None
    max_clicks: int | None = Field(default=None, ge=1, le=100_000_000)
    password: str | None = Field(default=None, min_length=4, max_length=128)
    redirect_type: int = Field(default=307)
    utm: UTMFields | None = None

    @field_validator("redirect_type")
    @classmethod
    def validate_redirect_type(cls, value: int) -> int:
        if value not in {301, 302, 307, 308}:
            raise ValueError("redirect_type must be 301, 302, 307 or 308")
        return value

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            tag = value.strip().lower()[:40]
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned[:20]


class LinkUpdate(ApiModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    destination_url: str | None = Field(default=None, min_length=10, max_length=4096)
    description: str | None = Field(default=None, max_length=1000)
    tags: list[str] | None = None
    campaign_id: str | None = None
    expires_at: datetime | None = None
    max_clicks: int | None = Field(default=None, ge=1, le=100_000_000)
    password: str | None = Field(default=None, min_length=4, max_length=128)
    clear_password: bool = False
    redirect_type: int | None = None
    is_active: bool | None = None
    is_archived: bool | None = None
    utm: UTMFields | None = None


class LinkResponse(ApiModel):
    id: str
    workspace_id: str
    campaign_id: str | None
    title: str
    slug: str
    destination_url: str
    description: str | None
    tags: list[str]
    utm: dict[str, str]
    is_active: bool
    is_archived: bool
    expires_at: datetime | None
    max_clicks: int | None
    redirect_type: int
    click_count: int
    unique_count: int
    state: str
    short_url: str
    password_protected: bool
    created_at: datetime
    updated_at: datetime


class PaginatedLinks(ApiModel):
    items: list[LinkResponse]
    total: int
    page: int
    size: int
    pages: int


class CampaignCreate(ApiModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    color: str = Field(default="#7c3aed", pattern=r"^#[0-9a-fA-F]{6}$")
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class CampaignResponse(ApiModel):
    id: str
    workspace_id: str
    name: str
    description: str | None
    color: str
    starts_at: datetime | None
    ends_at: datetime | None
    link_count: int = 0
    click_count: int = 0
    created_at: datetime
    updated_at: datetime


class AnalyticsSeriesPoint(ApiModel):
    label: str
    clicks: int
    unique: int


class DimensionPoint(ApiModel):
    name: str
    value: int
    percentage: float


class RecentEvent(ApiModel):
    id: str
    link_id: str
    link_title: str
    slug: str
    referrer: str
    country: str
    device: str
    browser: str
    is_unique: bool
    occurred_at: datetime


class DashboardSummary(ApiModel):
    period_days: int
    totals: dict[str, int | float]
    comparison: dict[str, float]
    series: list[AnalyticsSeriesPoint]
    top_links: list[dict[str, Any]]
    devices: list[DimensionPoint]
    browsers: list[DimensionPoint]
    countries: list[DimensionPoint]
    referrers: list[DimensionPoint]
    recent_events: list[RecentEvent]


class LinkAnalytics(DashboardSummary):
    link: LinkResponse


class SystemStatus(ApiModel):
    status: str
    version: str
    environment: str
    database: str
    cache: str
    queue: str
    timestamp: datetime
