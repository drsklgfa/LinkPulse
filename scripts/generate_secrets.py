from __future__ import annotations

import secrets


if __name__ == "__main__":
    print("SECRET_KEY=" + secrets.token_urlsafe(48))
    print("DEMO_PASSWORD=" + secrets.token_urlsafe(18))
    print("ADMIN_PASSWORD=" + secrets.token_urlsafe(22))
