"""ISLI tools wrapping the non-admin /api/staff backend endpoints."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, SuccessResponse, fuzzy_search

router = APIRouter(tags=["staff"])


class LawyerCreate(BaseModel):
    email: EmailStr = Field(..., description="Account email")
    password: str = Field(..., description="Initial password")
    first_name: str = Field(..., description="First name")
    last_name: str = Field(..., description="Last name")
    bar_number: str = Field(..., description="Bar number, unique within the firm")
    specialization: Optional[str] = Field(None, description="Practice specialization")
    license_expiry_date: Optional[datetime] = Field(None, description="License expiry ISO date-time")
    is_active: bool = Field(True, description="Whether the account is active")


class LawyerUpdate(BaseModel):
    lawyer_id: UUID = Field(..., description="Lawyer UUID")
    bar_number: Optional[str] = None
    specialization: Optional[str] = None
    license_expiry_date: Optional[datetime] = None
    is_active: Optional[bool] = None


class SecretaryCreate(BaseModel):
    email: EmailStr = Field(..., description="Account email")
    password: str = Field(..., description="Initial password")
    first_name: str = Field(..., description="First name")
    last_name: str = Field(..., description="Last name")
    position: Optional[str] = Field(None, description="Job position")
    join_date: Optional[datetime] = Field(None, description="Join ISO date-time")
    can_manage_clients: bool = Field(True, description="Permission: manage clients")
    can_schedule_appointments: bool = Field(True, description="Permission: schedule appointments")
    can_upload_documents: bool = Field(True, description="Permission: upload documents")
    can_manage_billing: bool = Field(False, description="Permission: manage billing")
    is_active: bool = Field(True, description="Whether the account is active")


class SecretaryUpdate(BaseModel):
    secretary_id: UUID = Field(..., description="Secretary UUID")
    position: Optional[str] = None
    join_date: Optional[datetime] = None
    can_manage_clients: Optional[bool] = None
    can_schedule_appointments: Optional[bool] = None
    can_upload_documents: Optional[bool] = None
    can_manage_billing: Optional[bool] = None
    is_active: Optional[bool] = None


class StaffByIdRequest(BaseModel):
    staff_id: UUID = Field(..., description="Staff UUID")


class StaffSearchRequest(LimitRequest):
    query: str = Field(..., description="Free-text query against bar number, specialization, or position")


@router.post("/list-lawyers")
async def list_lawyers(
    body: LimitRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List lawyers in the user's firm."""
    lawyers: List[dict] = await backend_request("GET", "/staff/lawyers", auth)
    return lawyers[: body.limit]


@router.post("/search-lawyers")
async def search_lawyers(
    body: StaffSearchRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Search lawyers by bar number or specialization."""
    lawyers: List[dict] = await backend_request("GET", "/staff/lawyers", auth)
    results = fuzzy_search(lawyers, body.query, ["bar_number", "specialization"])
    return results[: body.limit]


@router.post("/create-lawyer")
async def create_lawyer(
    body: LawyerCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new lawyer account in the firm (owner or admin)."""
    return await backend_request(
        "POST", "/staff/lawyers", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-lawyer")
async def update_lawyer(
    body: LawyerUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update a lawyer's profile."""
    return await backend_request(
        "PUT",
        f"/staff/lawyers/{body.lawyer_id}",
        auth,
        json=body.model_dump(mode="json", exclude_unset=True),
    )


@router.post("/list-secretaries")
async def list_secretaries(
    body: LimitRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List secretaries in the user's firm."""
    secretaries: List[dict] = await backend_request("GET", "/staff/secretaries", auth)
    return secretaries[: body.limit]


@router.post("/search-secretaries")
async def search_secretaries(
    body: StaffSearchRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Search secretaries by position."""
    secretaries: List[dict] = await backend_request("GET", "/staff/secretaries", auth)
    results = fuzzy_search(secretaries, body.query, ["position"])
    return results[: body.limit]


@router.post("/create-secretary")
async def create_secretary(
    body: SecretaryCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new secretary account in the firm (owner or admin)."""
    return await backend_request(
        "POST", "/staff/secretaries", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-secretary")
async def update_secretary(
    body: SecretaryUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update a secretary's profile and permissions."""
    return await backend_request(
        "PUT",
        f"/staff/secretaries/{body.secretary_id}",
        auth,
        json=body.model_dump(mode="json", exclude_unset=True),
    )
