"""Automated tests for ilawyer-isli-skill ISLI v2.0 compliance and tool behavior."""

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import jwt
import pytest
import yaml
from fastapi.testclient import TestClient

# Ensure JWT_SECRET is set before importing app/auth
TEST_SECRET = "test-isli-secret-key-32-bytes-long"
os.environ.setdefault("JWT_SECRET", TEST_SECRET)

import auth as auth_module
import backend_client
import main as main_module


@pytest.fixture(autouse=True)
def _reset_settings(monkeypatch):
    monkeypatch.setattr(auth_module.settings, "JWT_SECRET", TEST_SECRET)
    monkeypatch.setattr(auth_module.settings, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(backend_client.settings, "LAWYER_SERVICE_EMAIL", "")
    monkeypatch.setattr(backend_client.settings, "LAWYER_SERVICE_PASSWORD", "")
    backend_client._service_token = None


def _make_token(
    *,
    sub: str | None = "user-123",
    secret: str = TEST_SECRET,
    exp_delta: timedelta = timedelta(minutes=10),
) -> str:
    payload: dict = {"exp": datetime.now(timezone.utc) + exp_delta}
    if sub is not None:
        payload["sub"] = sub
    return jwt.encode(payload, secret, algorithm="HS256")


def test_health_endpoint():
    with TestClient(main_module.app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"


def test_well_known_manifest_matches_yaml():
    manifest_yaml = yaml.safe_load(
        (Path(__file__).parent.parent / "isli-skill.yaml").read_text(encoding="utf-8")
    )
    with TestClient(main_module.app) as client:
        resp = client.get("/.well-known/isli-manifest")
        assert resp.status_code == 200
        data = resp.json()
        assert data["isli_version"] == "2.0"
        assert data["id"] == "ilawyer-isli-skill"
        assert data["auth"]["type"] == "internal_jwt"
        assert len(data["config"]) >= 1
        assert data["config"][0]["default"] == "https://lawyer.wan.ma/api"
        assert data == manifest_yaml


def test_all_manifest_tools_have_post_routes():
    manifest_yaml = yaml.safe_load(
        (Path(__file__).parent.parent / "isli-skill.yaml").read_text(encoding="utf-8")
    )
    openapi_paths = main_module.app.openapi()["paths"]
    for tool in manifest_yaml["tools"]:
        path = f"/{tool['endpoint']}"
        assert path in openapi_paths, f"Missing route {path} for tool {tool['name']}"
        assert "post" in openapi_paths[path]


def test_auth_enforcement():
    with TestClient(main_module.app) as client:
        # Missing X-Internal-Auth header
        assert client.post("/list-clients", json={}).status_code == 422

        # Invalid signature
        bad_token = _make_token(secret="wrong-secret-key-32-bytes-long!!")
        assert (
            client.post(
                "/list-clients",
                json={},
                headers={"X-Internal-Auth": bad_token},
            ).status_code
            == 401
        )

        # Expired token
        expired = _make_token(exp_delta=timedelta(minutes=-5))
        assert (
            client.post(
                "/list-clients",
                json={},
                headers={"X-Internal-Auth": expired},
            ).status_code
            == 401
        )

        # Missing 'sub' claim
        no_sub = _make_token(sub=None)
        assert (
            client.post(
                "/list-clients",
                json={},
                headers={"X-Internal-Auth": no_sub},
            ).status_code
            == 401
        )


def test_create_case_serializes_uuids_and_datetimes(monkeypatch):
    captured: dict = {}

    async def fake_request(method, url, json=None, params=None, headers=None):
        captured["method"] = method
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        return httpx.Response(
            200,
            json={"id": str(uuid4()), **(json or {})},
            request=httpx.Request(method, f"https://lawyer.wan.ma/api{url}"),
        )

    class FakeClient:
        is_closed = False

        async def request(self, method, url, json=None, params=None, headers=None):
            return await fake_request(method, url, json=json, params=params, headers=headers)

        async def aclose(self):
            pass

    monkeypatch.setattr(backend_client, "get_client", lambda: FakeClient())

    jurisdiction_id = uuid4()
    lawyer_id = uuid4()
    client_id = uuid4()
    token = _make_token()

    with TestClient(main_module.app) as client:
        resp = client.post(
            "/create-case",
            json={
                "title": "Contract Dispute",
                "case_number": "CASE-2026-001",
                "jurisdiction_id": str(jurisdiction_id),
                "lawyer_id": str(lawyer_id),
                "client_ids": [str(client_id)],
                "next_hearing_date": "2026-12-15T09:30:00Z",
            },
            headers={"X-Internal-Auth": token},
        )
        assert resp.status_code == 200
        assert captured["json"]["jurisdiction_id"] == str(jurisdiction_id)
        assert isinstance(captured["json"]["jurisdiction_id"], str)
        assert isinstance(captured["json"]["next_hearing_date"], str)
        assert captured["json"]["client_ids"] == [str(client_id)]


def test_summarize_firm_status_concurrent(monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    in_two_days = (now + timedelta(days=2)).isoformat()
    yesterday = (now - timedelta(days=1)).isoformat()

    async def fake_request(method, url, json=None, params=None, headers=None):
        data_map = {
            "/clients/": [{"id": "c1"}, {"id": "c2"}],
            "/cases/": [{"id": "case1", "status": "OPEN", "is_urgent": True}],
            "/appointments/": [{"id": "a1", "start_time": in_two_days}],
            "/invoices/": [
                {
                    "id": "inv1",
                    "due_date": yesterday,
                    "total_amount": 1000,
                    "paid_amount": 250,
                }
            ],
            "/time-entries/": [
                {"id": "t1", "is_billable": True, "is_billed": False, "hours": 3.5, "amount": 700}
            ],
        }
        return httpx.Response(
            200,
            json=data_map[url],
            request=httpx.Request(method, f"https://lawyer.wan.ma/api{url}"),
        )

    class FakeClient:
        is_closed = False

        async def request(self, method, url, json=None, params=None, headers=None):
            return await fake_request(method, url, json=json, params=params, headers=headers)

        async def aclose(self):
            pass

    monkeypatch.setattr(backend_client, "get_client", lambda: FakeClient())

    with TestClient(main_module.app) as client:
        resp = client.post(
            "/summarize-firm-status",
            json={},
            headers={"X-Internal-Auth": _make_token()},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["counts"]["clients"] == 2
        assert body["counts"]["open_cases"] == 1
        assert len(body["urgent_cases"]) == 1
        assert len(body["upcoming_appointments"]) == 1
        assert body["financials"]["total_outstanding"] == 750.0
        assert body["financials"]["overdue_invoice_count"] == 1
        assert body["financials"]["unbilled_hours"] == 3.5
        assert body["financials"]["unbilled_value"] == 700.0


def test_service_account_fallback_on_401(monkeypatch):
    monkeypatch.setattr(backend_client.settings, "LAWYER_SERVICE_EMAIL", "owner@demo.local")
    monkeypatch.setattr(backend_client.settings, "LAWYER_SERVICE_PASSWORD", "demo")

    calls: list[tuple[str, str, str | None]] = []

    class FakeClient:
        is_closed = False

        async def request(self, method, url, json=None, params=None, headers=None):
            auth_hdr = (headers or {}).get("Authorization")
            calls.append((method, url, auth_hdr))
            req = httpx.Request(method, f"https://lawyer.wan.ma/api{url}")
            if auth_hdr == "Bearer svc-token":
                return httpx.Response(200, json=[{"id": "c1", "first_name": "Ali"}], request=req)
            return httpx.Response(401, json={"detail": "Invalid token"}, request=req)

        async def post(self, url, json=None, data=None):
            calls.append(("POST", url, None))
            return httpx.Response(
                200,
                json={"access_token": "svc-token"},
                request=httpx.Request("POST", f"https://lawyer.wan.ma/api{url}"),
            )

        async def aclose(self):
            pass

    monkeypatch.setattr(backend_client, "get_client", lambda: FakeClient())

    with TestClient(main_module.app) as client:
        resp = client.post(
            "/list-clients",
            json={},
            headers={"X-Internal-Auth": _make_token()},
        )
        assert resp.status_code == 200
        assert resp.json() == [{"id": "c1", "first_name": "Ali"}]
        assert ("POST", "/auth/login", None) in calls
