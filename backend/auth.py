from __future__ import annotations

from fastapi import Header, HTTPException, status

from backend.config import settings


def require_api_key(authorization: str = Header(default="")) -> None:
    expected = f"Bearer {settings.api_key}"
    if authorization != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )

