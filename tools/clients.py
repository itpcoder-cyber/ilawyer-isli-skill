"""ISLI tools wrapping the /api/clients backend endpoints."""

from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, SuccessResponse, fuzzy_search

router = APIRouter(tags=["clients"])


class ClientCreate(BaseModel):
    first_name: str = Field(..., description="Client first name")
    last_name: str = Field(..., description="Client last name")
    email: Optional[str] = Field(None, description="Email address")
    phone_number: Optional[str] = Field(None, description="Phone number")
    address: Optional[str] = Field(None, description="Physical address")
    id_number: Optional[str] = Field(None, description="Government or internal ID")
    type: str = Field("INDIVIDUAL", description="INDIVIDUAL | CORPORATE | GOVERNMENT | NONPROFIT")
    company_name: Optional[str] = Field(None, description="Company display name when type is CORPORATE")
    tax_id: Optional[str] = Field(None, description="Tax identifier")
    notes: Optional[str] = Field(None, description="Free-form notes")


class ClientUpdate(BaseModel):
    client_id: UUID = Field(..., description="Client UUID")
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    id_number: Optional[str] = None
    type: Optional[str] = None
    company_name: Optional[str] = None
    tax_id: Optional[str] = None
    notes: Optional[str] = None


class ClientSearchRequest(LimitRequest):
    query: str = Field(..., description="Substring to match against name, email, phone, id_number, or company")


class ClientByIdRequest(BaseModel):
    client_id: UUID = Field(..., description="Client UUID")


@router.post("/search-clients")
async def search_clients(
    body: ClientSearchRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Search clients in the user's firm by free-text query."""
    clients: List[dict] = await backend_request("GET", "/clients/", auth)
    results = fuzzy_search(
        clients,
        body.query,
        [
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "id_number",
            "company_name",
        ],
    )
    return results[: body.limit]


@router.post("/list-clients")
async def list_clients(
    body: LimitRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List active clients for the user's firm."""
    clients: List[dict] = await backend_request("GET", "/clients/", auth)
    return clients[: body.limit]


@router.post("/get-client")
async def get_client(
    body: ClientByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get a single client by UUID."""
    return await backend_request("GET", f"/clients/{body.client_id}", auth)


@router.post("/create-client")
async def create_client(
    body: ClientCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new client in the user's firm."""
    return await backend_request(
        "POST", "/clients/", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-client")
async def update_client(
    body: ClientUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update an existing client."""
    client_id = body.client_id
    payload = body.model_dump(mode="json", exclude_unset=True)
    payload.pop("client_id", None)
    return await backend_request("PUT", f"/clients/{client_id}", auth, json=payload)


@router.post("/delete-client")
async def delete_client(
    body: ClientByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Soft-deactivate a client."""
    result = await backend_request("DELETE", f"/clients/{body.client_id}", auth)
    return SuccessResponse(detail=result.get("message") if isinstance(result, dict) else None)
