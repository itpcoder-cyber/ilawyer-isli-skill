"""ISLI tools wrapping the non-admin /api/law-firms backend endpoints."""

from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import SuccessResponse

router = APIRouter(tags=["law-firms"])


class LawFirmUpdate(BaseModel):
    law_firm_id: UUID = Field(..., description="Law firm UUID")
    name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    tax_id: Optional[str] = None
    logo_data_url: Optional[str] = None


class LawFirmByIdRequest(BaseModel):
    law_firm_id: UUID = Field(..., description="Law firm UUID")


@router.post("/get-law-firm")
async def get_law_firm(
    body: LawFirmByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get details of the user's law firm. Owners can update; admins manage creation/deletion separately."""
    return await backend_request("GET", f"/law-firms/{body.law_firm_id}", auth)


@router.post("/list-law-firms")
async def list_law_firms(
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List law firms accessible to the current user (typically one firm for non-admins)."""
    return await backend_request("GET", "/law-firms/", auth)


@router.post("/update-law-firm")
async def update_law_firm(
    body: LawFirmUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update law firm profile (owner or admin)."""
    firm_id = body.law_firm_id
    payload = body.model_dump(mode="json", exclude_unset=True)
    payload.pop("law_firm_id", None)
    return await backend_request("PUT", f"/law-firms/{firm_id}", auth, json=payload)
