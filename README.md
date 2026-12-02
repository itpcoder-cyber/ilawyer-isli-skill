# iLawyer ISLI Skill

ISLI v2.0 Universal Skill Runtime skill for the **lawyer.wan.ma** law practice management backend.

## What it does

This skill exposes the non-admin endpoints of the existing FastAPI backend to the ISLI AI system:

- **Clients** — search, list, get, create, update, deactivate
- **Cases / matters** — search, list, get, create, update
- **Appointments** — search, list, get, create, update, delete
- **Time entries** — list, get, create, update, delete
- **Invoices** — list, get, create, apply payments
- **Law firm profile** — list, get, update (owner/admin)
- **Staff** — list/search lawyers and secretaries, create, update
- **Summary** — cross-cutting firm status snapshot

Admin-only endpoints (`/api/users`, firm creation/deletion) are intentionally excluded.

## ISLI container contract

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | `GET` | Health check returning `{"status": "ok"}` |
| `/.well-known/isli-manifest` | `GET` | Serves `isli-skill.yaml` as JSON |
| `/{tool_endpoint}` | `POST` | One route per tool defined in the manifest |

## Authentication

ISLI Core sends an `X-Internal-Auth` header containing a JWT. The skill:

1. Verifies the JWT using `JWT_SECRET`.
2. Forwards the **same token** as an `Authorization: Bearer <token>` header to the lawyer.wan.ma backend.

For this to work seamlessly, the ISLI Core JWT secret and the backend `JWT_SECRET_KEY` should be the same value. If they differ, the skill can also be configured with a service account (see optional env vars below) as a fallback, but that requires a small backend middleware change.

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `JWT_SECRET` | Yes | Secret used to verify the ISLI `X-Internal-Auth` JWT. Should match the backend `JWT_SECRET_KEY` for token forwarding. |
| `LAWYER_API_BASE_URL` | No | Base URL of the backend. Default: `https://lawyer.wan.ma/api`. |
| `JWT_ALGORITHM` | No | Algorithm for JWT verification. Default: `HS256`. |
| `BACKEND_TIMEOUT` | No | HTTP timeout in seconds for backend calls. Default: `30`. |
| `PORT` | No | Port the skill listens on. Default: `8001` (must match `isli-skill.yaml`). |
| `LAWYER_SERVICE_EMAIL` | No | Optional service-account email for backend login fallback. |
| `LAWYER_SERVICE_PASSWORD` | No | Optional service-account password for backend login fallback. |
| `LAWYER_SERVICE_LOGIN_PATH` | No | Login endpoint path for the optional service-account fallback. Default: `/auth/login`. |

## Local development

```bash
# From the ilawyer-isli-skill folder
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run against https://lawyer.wan.ma/api
JWT_SECRET=lawfirms_dev_secret_jwt_key_super_secure_12345 \
LAWYER_API_BASE_URL=https://lawyer.wan.ma/api \
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

Test the manifest and run automated tests:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/.well-known/isli-manifest

# Run test suite
JWT_SECRET=test-secret pytest -v
```

## Docker build

```bash
docker build -t ilawyer-isli-skill .
docker run -p 8001:8001 \
  -e JWT_SECRET=lawfirms_dev_secret_jwt_key_super_secure_12345 \
  -e LAWYER_API_BASE_URL=https://lawyer.wan.ma/api \
  ilawyer-isli-skill
```

## ISLI registry submission

1. Push this repository to `https://github.com/itpcoder-cyber/ilawyer-isli-skill`.
2. Add the following entry to the ISLI registry `index.json`:

```json
{
  "id": "ilawyer-isli-skill",
  "name": "iLawyer ISLI Skill",
  "description": "Query and manage the lawyer.wan.ma law practice: clients, cases, appointments, time entries, invoices, firm profile, and staff.",
  "author": "lawyer.wan.ma",
  "git_url": "https://github.com/itpcoder-cyber/ilawyer-isli-skill",
  "tags": ["workspace", "legal", "law", "practice-management"],
  "version": "1.0.0"
}
```

3. Ensure the repository root contains `isli-skill.yaml`, `Dockerfile`, `CHANGELOG.md`, and `main.py`.

## Notes / limitations

- The skill is a thin, stateless proxy. All business rules, authorization, and data validation remain in the lawyer.wan.ma backend.
- Backend endpoints that do not exist yet (case events, case documents, editor documents, library, laws, chat, friends, search) are not exposed by this skill. They can be added once the backend provides matching REST endpoints.
- `create_time_entry` requires the ISLI token to belong to a user with a lawyer profile in the backend.
