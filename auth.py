"""ISLI internal-JWT authentication helpers."""

from typing import Any, Dict
import jwt
from fastapi import Header, HTTPException

from config import get_settings

settings = get_settings()


def verify_isli_token(token: str) -> Dict[str, Any]:
    """Decode and validate the X-Internal-Auth JWT from ISLI Core."""
    if not settings.JWT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="JWT_SECRET is not configured; skill cannot verify ISLI tokens.",
        )

    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="ISLI token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid ISLI token") from exc

    if "sub" not in payload:
        raise HTTPException(
            status_code=401, detail="ISLI token is missing the required 'sub' claim"
        )

    return payload


class IsliAuth:
    """Lightweight container for the verified ISLI token and its claims."""

    def __init__(self, token: str, payload: Dict[str, Any]):
        self.token = token
        self.payload = payload
        self.user_id = payload.get("sub")
        self.role = payload.get("role")

    def backend_headers(self) -> Dict[str, str]:
        """Headers to use when calling the lawyer.wan.ma backend.

        By default we forward the same JWT as an OAuth2 Bearer token, which is
        exactly what the existing backend already accepts.
        """
        return {"Authorization": f"Bearer {self.token}"}


async def get_isli_auth(
    x_internal_auth: str = Header(..., alias="X-Internal-Auth")
) -> IsliAuth:
    """Dependency that verifies the ISLI token and makes it available."""
    payload = verify_isli_token(x_internal_auth)
    return IsliAuth(token=x_internal_auth, payload=payload)
