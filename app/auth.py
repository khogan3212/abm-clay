import secrets

from fastapi import Header, HTTPException

from app.config import settings


def require_token(x_service_token: str = Header(default="")) -> None:
    """Reject requests without the shared token. Does nothing if no token is set."""
    expected = settings.service_token
    if expected and not secrets.compare_digest(x_service_token.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="missing or wrong X-Service-Token")
