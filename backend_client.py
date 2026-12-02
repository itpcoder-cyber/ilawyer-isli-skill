"""HTTP client for forwarding validated ISLI calls to the lawyer.wan.ma backend."""

import asyncio
from typing import Any, Dict, Optional
import httpx
from fastapi import HTTPException

from config import get_settings
from auth import IsliAuth

settings = get_settings()

_client: Optional[httpx.AsyncClient] = None
_service_token: Optional[str] = None
_service_login_lock = asyncio.Lock()


def get_client() -> httpx.AsyncClient:
    """Return a reusable async HTTP client for the backend."""
    global _client
    if _client is None or _client.is_closed:
        limits = httpx.Limits(
            max_connections=100,
            max_keepalive_connections=20,
            keepalive_expiry=settings.KEEPALIVE_EXPIRY_SECONDS,
        )
        _client = httpx.AsyncClient(
            base_url=settings.LAWYER_API_BASE_URL.rstrip("/"),
            timeout=settings.BACKEND_TIMEOUT,
            limits=limits,
        )
    return _client


async def close_client() -> None:
    """Close the global client and clear cached service token (used on shutdown)."""
    global _client, _service_token
    if _client and not _client.is_closed:
        await _client.aclose()
    _client = None
    _service_token = None


def _has_service_account() -> bool:
    return bool(settings.LAWYER_SERVICE_EMAIL and settings.LAWYER_SERVICE_PASSWORD)


async def _get_service_token(
    client: httpx.AsyncClient, *, force_refresh: bool = False
) -> Optional[str]:
    """Authenticate using the configured service account and cache the bearer token."""
    global _service_token
    if not _has_service_account():
        return None

    async with _service_login_lock:
        if _service_token and not force_refresh:
            return _service_token

        login_path = settings.LAWYER_SERVICE_LOGIN_PATH
        if not login_path.startswith("/"):
            login_path = f"/{login_path}"

        resp = await client.post(
            login_path,
            json={
                "email": settings.LAWYER_SERVICE_EMAIL,
                "password": settings.LAWYER_SERVICE_PASSWORD,
            },
        )
        if resp.status_code in (404, 422):
            resp = await client.post(
                "/auth/token",
                data={
                    "username": settings.LAWYER_SERVICE_EMAIL,
                    "password": settings.LAWYER_SERVICE_PASSWORD,
                },
            )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("access_token") or data.get("token")
        if not token:
            raise HTTPException(
                status_code=502,
                detail="Service-account login succeeded but did not return an access token.",
            )
        _service_token = token
        return _service_token


async def backend_request(
    method: str,
    path: str,
    auth: IsliAuth,
    *,
    json: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
) -> Any:
    """Make a verified call to the backend on behalf of the ISLI user."""
    client = get_client()
    url = path if path.startswith("/") else f"/{path}"
    headers = auth.backend_headers()

    try:
        response = await client.request(
            method.upper(), url, json=json, params=params, headers=headers
        )
        if response.status_code == 401 and _has_service_account():
            used_cached = _service_token is not None
            token = await _get_service_token(client, force_refresh=False)
            if token:
                response = await client.request(
                    method.upper(),
                    url,
                    json=json,
                    params=params,
                    headers={"Authorization": f"Bearer {token}"},
                )
                if response.status_code == 401 and used_cached:
                    token = await _get_service_token(client, force_refresh=True)
                    if token:
                        response = await client.request(
                            method.upper(),
                            url,
                            json=json,
                            params=params,
                            headers={"Authorization": f"Bearer {token}"},
                        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        detail: Any = exc.response.text
        try:
            detail = exc.response.json()
        except Exception:
            pass
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Backend API unavailable ({settings.LAWYER_API_BASE_URL}): {exc}",
        ) from exc

    if response.status_code == 204:
        return None

    if not response.content:
        return {}

    try:
        return response.json()
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Backend returned non-JSON response: {response.text[:200]}",
        ) from exc
