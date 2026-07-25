from __future__ import annotations

import ipaddress
import re
import secrets
import string
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from app.config import get_settings


RESERVED_SLUGS = {
    "api", "app", "admin", "docs", "redoc", "health", "ready", "metrics", "login",
    "register", "logout", "settings", "analytics", "campaigns", "links", "static", "assets",
    "favicon.ico", "robots.txt", "sitemap.xml", "ws", "r",
}
SLUG_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{2,79}$")
ALPHABET = string.ascii_letters + string.digits


def normalize_slug(value: str) -> str:
    slug = value.strip().replace(" ", "-")
    slug = re.sub(r"[^a-zA-Z0-9_-]", "", slug)
    if not SLUG_PATTERN.fullmatch(slug):
        raise ValueError("Slug must contain 3-80 letters, numbers, hyphens or underscores")
    if slug.lower() in RESERVED_SLUGS:
        raise ValueError("This slug is reserved")
    return slug


def generate_slug(length: int = 7) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def validate_destination_url(value: str) -> str:
    settings = get_settings()
    url = value.strip()
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are allowed")
    if not parsed.hostname:
        raise ValueError("Destination URL must contain a hostname")
    hostname = parsed.hostname.lower()
    if not settings.allow_private_targets:
        if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
            raise ValueError("Private or local destinations are disabled")
        try:
            address = ipaddress.ip_address(hostname)
            if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
                raise ValueError("Private or local destinations are disabled")
        except ValueError as exc:
            if str(exc) == "Private or local destinations are disabled":
                raise
    return urlunparse((parsed.scheme.lower(), parsed.netloc, parsed.path or "/", parsed.params, parsed.query, parsed.fragment))


def apply_utm(url: str, utm: dict[str, str] | None) -> str:
    if not utm:
        return url
    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    for key, value in utm.items():
        if value and key in {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"}:
            query[key] = value
    return urlunparse(parsed._replace(query=urlencode(query)))


def link_state(is_active: bool, is_archived: bool, deleted_at: datetime | None, expires_at: datetime | None, max_clicks: int | None, click_count: int) -> str:
    now = datetime.utcnow()
    if deleted_at:
        return "deleted"
    if is_archived:
        return "archived"
    if not is_active:
        return "paused"
    if expires_at and expires_at <= now:
        return "expired"
    if max_clicks is not None and click_count >= max_clicks:
        return "limit_reached"
    return "active"


def parse_user_agent(user_agent: str) -> tuple[str, str, str]:
    ua = (user_agent or "").lower()
    if any(token in ua for token in ("iphone", "android", "mobile")):
        device = "Mobile"
    elif any(token in ua for token in ("ipad", "tablet")):
        device = "Tablet"
    elif any(token in ua for token in ("bot", "crawler", "spider")):
        device = "Bot"
    else:
        device = "Desktop"

    if "edg/" in ua:
        browser = "Edge"
    elif "chrome/" in ua and "chromium" not in ua:
        browser = "Chrome"
    elif "firefox/" in ua:
        browser = "Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        browser = "Safari"
    elif "curl/" in ua:
        browser = "curl"
    else:
        browser = "Other"

    if "windows" in ua:
        os_name = "Windows"
    elif "android" in ua:
        os_name = "Android"
    elif any(token in ua for token in ("iphone", "ipad", "ios")):
        os_name = "iOS"
    elif "mac os" in ua or "macintosh" in ua:
        os_name = "macOS"
    elif "linux" in ua:
        os_name = "Linux"
    else:
        os_name = "Other"
    return device, browser, os_name


def safe_referrer(value: str | None) -> str:
    if not value:
        return "Direct"
    parsed = urlparse(value)
    return parsed.hostname or "Direct"
