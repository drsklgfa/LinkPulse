from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Membership, RefreshSession, User, Workspace, utcnow
from app.schemas import RegisterRequest, TokenResponse
from app.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password


SLUGIFY_PATTERN = re.compile(r"[^a-z0-9]+")


def _workspace_slug(name: str, db: Session) -> str:
    base = SLUGIFY_PATTERN.sub("-", name.lower()).strip("-")[:60] or "workspace"
    candidate = base
    suffix = 2
    while db.scalar(select(Workspace.id).where(Workspace.slug == candidate)):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def issue_token_pair(db: Session, user: User, workspace_id: str | None = None) -> TokenResponse:
    if workspace_id is None:
        workspace_id = db.scalar(
            select(Membership.workspace_id).where(Membership.user_id == user.id).order_by(Membership.created_at.asc()).limit(1)
        )
    access_token, access_expires = create_access_token(user.id, workspace_id, user.role)
    refresh_token, jti, refresh_expires = create_refresh_token(user.id)
    db.add(
        RefreshSession(
            jti=jti,
            user_id=user.id,
            expires_at=refresh_expires.replace(tzinfo=None),
        )
    )
    db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        access_expires_at=access_expires,
        refresh_expires_at=refresh_expires,
    )


def register_user(db: Session, payload: RegisterRequest) -> TokenResponse:
    email = payload.email.lower().strip()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.flush()
        workspace = Workspace(
            name=payload.workspace_name.strip(),
            slug=_workspace_slug(payload.workspace_name, db),
            owner_id=user.id,
        )
        db.add(workspace)
        db.flush()
        db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner"))
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create account") from exc
    return issue_token_pair(db, user, workspace.id)


def authenticate(db: Session, email: str, password: str) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == email.lower().strip()))
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")
    return issue_token_pair(db, user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token") from exc
    session = db.scalar(select(RefreshSession).where(RefreshSession.jti == payload.get("jti")))
    now = utcnow()
    if not session or session.revoked_at or session.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh session is no longer valid")
    user = db.get(User, payload.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User is unavailable")
    session.revoked_at = now
    db.commit()
    return issue_token_pair(db, user)


def revoke_refresh_token(db: Session, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except Exception:
        return
    session = db.scalar(select(RefreshSession).where(RefreshSession.jti == payload.get("jti")))
    if session and not session.revoked_at:
        session.revoked_at = utcnow()
        db.commit()
