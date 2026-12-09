"""Short-lived signed browser sessions; provider credentials stay server-side."""
import hashlib
import hmac
import os
import secrets
import time


class BrowserAccess:
    cookie_name = "browser_session"
    ttl = 3600

    def __init__(self):
        self.production = os.getenv("APP_ENV", "development") == "production"
        self.password = os.getenv("ACCESS_PASSWORD", "")
        secret = os.getenv("SESSION_SECRET", "")
        if self.production and (not self.password or len(secret) < 32):
            raise RuntimeError("Production requires ACCESS_PASSWORD and a random SESSION_SECRET of at least 32 characters")
        self.secret = (secret or secrets.token_urlsafe(32)).encode()
        self.allowed_origins = {
            item.strip().rstrip("/") for item in os.getenv("ALLOWED_ORIGINS", "").split(",") if item.strip()
        }

    def allowed_origin(self, origin, own_origin):
        if not origin:
            return True
        return origin.rstrip("/") == own_origin.rstrip("/") or origin.rstrip("/") in self.allowed_origins

    def sign(self, payload):
        return hmac.new(self.secret, payload.encode(), hashlib.sha256).hexdigest()

    def issue(self):
        payload = f"{secrets.token_hex(16)}:{int(time.time()) + self.ttl}"
        return f"{payload}.{self.sign(payload)}"

    def owner(self, token):
        try:
            payload, signature = token.rsplit(".", 1)
            owner, expiry = payload.split(":", 1)
            expires = int(expiry)
            if len(owner) != 32 or any(c not in "0123456789abcdef" for c in owner):
                return None
            if not time.time() < expires <= time.time() + self.ttl + 5:
                return None
            return owner if hmac.compare_digest(signature, self.sign(payload)) else None
        except (AttributeError, TypeError, ValueError):
            return None

    def authenticate(self, supplied):
        return hmac.compare_digest(supplied.encode(), self.password.encode())

    def set_cookie(self, response, token, request):
        response.set_cookie(self.cookie_name, token, max_age=self.ttl,
            httponly=True, secure=self.production or request.url.scheme == "https",
            samesite="strict")
        response.headers["Cache-Control"] = "no-store"


LOGIN = """<!doctype html><html lang="zh"><meta charset="utf-8">
<title>Sign in / 登录</title><form method="post" action="/api/auth">
<h1>Sign in / 登录</h1><label>Access password / 访问密码
<input type="password" name="password" autocomplete="current-password"></label>
<button type="submit">Continue / 进入</button></form></html>"""
