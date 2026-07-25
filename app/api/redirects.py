from __future__ import annotations

import time
from datetime import datetime, timezone
from urllib.parse import parse_qs

from fastapi import APIRouter, Depends, HTTPException, Request, Response, WebSocket, WebSocketDisconnect, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.domain import link_state, parse_user_agent, safe_referrer
from app.models import Membership, ShortLink, User, utcnow
from app.realtime import manager
from app.security import decode_token, make_unlock_token, stable_hash, verify_password, verify_unlock_token
from app.services.click_service import enqueue_click, process_click_inline
from app.services.link_service import resolve_link


router = APIRouter(tags=["Redirects"])


def _client_ip(request: Request) -> str:
    settings = get_settings()
    if settings.trusted_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",", 1)[0].strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return request.client.host if request.client else "0.0.0.0"


def _geo(request: Request) -> tuple[str, str, str]:
    country = request.headers.get("cf-ipcountry") or request.headers.get("x-vercel-ip-country") or "Unknown"
    region = request.headers.get("x-vercel-ip-country-region") or "Unknown"
    city = request.headers.get("x-vercel-ip-city") or "Unknown"
    return country[:80], region[:120], city[:120]


def _password_page(slug: str, error: str | None = None) -> HTMLResponse:
    message = f'<p class="error">{error}</p>' if error else ""
    html = f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Protected link · LinkPulse</title><style>
body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b1020;color:#eef2ff;font-family:Inter,system-ui,sans-serif}}
.card{{width:min(420px,calc(100% - 40px));padding:32px;border:1px solid #293152;border-radius:22px;background:#111831;box-shadow:0 24px 80px #0008}}
.logo{{font-weight:800;font-size:20px;margin-bottom:28px}}h1{{font-size:26px;margin:0 0 8px}}p{{color:#aeb9d7;line-height:1.5}}input{{box-sizing:border-box;width:100%;padding:14px;border-radius:12px;border:1px solid #374263;background:#0b1020;color:white;margin:14px 0}}
button{{width:100%;padding:14px;border:0;border-radius:12px;background:linear-gradient(135deg,#8b5cf6,#22d3ee);color:#071018;font-weight:800;cursor:pointer}}.error{{color:#fca5a5}}
</style></head><body><main class='card'><div class='logo'>◈ LinkPulse Studio</div><h1>Protected destination</h1><p>Enter the password supplied by the link owner.</p>{message}<form method='post' action='/r/{slug}/unlock'><input name='password' type='password' required autofocus autocomplete='current-password'><button type='submit'>Continue securely</button></form></main></body></html>"""
    return HTMLResponse(html)


@router.get("/r/{slug}")
async def redirect(slug: str, request: Request, db: Session = Depends(get_db)) -> Response:
    started = time.perf_counter()
    resolved = resolve_link(db, slug)
    if not resolved:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Short link not found")
    state = resolved.get("state")
    if state == "expired" or state == "limit_reached":
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="This short link is no longer available")
    if state != "active":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This short link is unavailable")
    if resolved.get("password_hash") and not verify_unlock_token(request.cookies.get("lp_unlock"), slug):
        return _password_page(slug)

    user_agent = request.headers.get("user-agent", "")
    device, browser, os_name = parse_user_agent(user_agent)
    ip = _client_ip(request)
    country, region, city = _geo(request)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    payload = {
        "link_id": resolved["id"],
        "visitor_hash": stable_hash(f"{ip}|{user_agent}|{today}", "visitor"),
        "ip_hash": stable_hash(ip, "ip"),
        "referrer": safe_referrer(request.headers.get("referer")),
        "country": country,
        "region": region,
        "city": city,
        "device": device,
        "browser": browser,
        "os": os_name,
        "user_agent": user_agent,
        "latency_ms": round((time.perf_counter() - started) * 1000, 3),
        "occurred_at": utcnow().isoformat(),
    }
    settings = get_settings()
    if settings.process_jobs_inline:
        await process_click_inline(db, payload)
    else:
        enqueue_click(db, payload)
    response = RedirectResponse(url=resolved["resolved_destination"], status_code=int(resolved.get("redirect_type", 307)))
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-LinkPulse-Cache"] = "active"
    return response


@router.post("/r/{slug}/unlock")
async def unlock(slug: str, request: Request, db: Session = Depends(get_db)) -> Response:
    body = (await request.body()).decode("utf-8", errors="replace")
    password = parse_qs(body).get("password", [""])[0]
    link = db.scalar(select(ShortLink).where(ShortLink.slug == slug, ShortLink.deleted_at.is_(None)))
    if not link or not link.password_hash or not verify_password(password, link.password_hash):
        return _password_page(slug, "Incorrect password. Please try again.")
    response = RedirectResponse(url=f"/r/{slug}", status_code=303)
    response.set_cookie("lp_unlock", make_unlock_token(slug), max_age=1800, httponly=True, samesite="lax", secure=get_settings().is_production)
    return response


@router.websocket("/ws/analytics")
async def analytics_socket(websocket: WebSocket, token: str) -> None:
    try:
        payload = decode_token(token, expected_type="access")
        user_id = payload.get("sub")
        workspace_id = payload.get("workspace_id")
        if not user_id or not workspace_id:
            await websocket.close(code=4401)
            return
        with SessionLocal() as db:
            membership = db.scalar(select(Membership).where(Membership.user_id == user_id, Membership.workspace_id == workspace_id))
            user = db.get(User, user_id)
            if not membership or not user or not user.is_active:
                await websocket.close(code=4403)
                return
        await manager.connect(workspace_id, websocket)
        await websocket.send_json({"type": "connected", "workspace_id": workspace_id})
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        if 'workspace_id' in locals():
            await manager.disconnect(workspace_id, websocket)
    except Exception:
        try:
            await websocket.close(code=4401)
        except Exception:
            pass
