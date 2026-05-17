from typing import Any

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import TIJ_AUTH_URL

security = HTTPBearer(auto_error=True)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict[str, Any]:
    token = credentials.credentials
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{TIJ_AUTH_URL}/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0,
        )
    if response.status_code in (401, 403):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    if response.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication failed")
    data = response.json()
    return {
        "id": data.get("id"),
        "authenticator": data.get("authenticator"),
        "role": data.get("role"),
        "firstName": data.get("firstName"),
        "lastName": data.get("lastName"),
    }


async def validate_token(token: str) -> dict[str, Any] | None:
    """Validate a raw JWT string. Returns user dict or None. Used for WebSocket auth."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{TIJ_AUTH_URL}/auth/me",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0,
            )
        if response.status_code != 200:
            return None
        data = response.json()
        return {
            "id": data.get("id"),
            "authenticator": data.get("authenticator"),
            "role": data.get("role"),
        }
    except Exception:
        return None
