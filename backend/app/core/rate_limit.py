from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import get_settings

settings = get_settings()


def _key(request) -> str:
    auth = request.headers.get("authorization")
    if auth:
        return f"auth:{auth[:40]}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(key_func=_key, default_limits=[settings.rate_limit_default])


def recommend_rate_limit(key: str) -> str:
    """Dynamic limit: looser for authenticated callers.

    slowapi 0.1.9 passes the key-function result (our `_key`) when the limit
    provider declares a `key` parameter, so we branch on the key prefix.
    """
    if key.startswith("auth:"):
        return settings.rate_limit_auth
    return settings.rate_limit_anon
