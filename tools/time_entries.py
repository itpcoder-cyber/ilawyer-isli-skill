"""ISLI tools wrapping the /api/time-entries backend endpoints."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, SuccessResponse

router = APIRouter(tags=["time-entries"])


class TimeEntryCreate(BaseModel):
    client_id: UUID = Field(..., description="Client UUID the time is logged for")
    case_id: Optional[UUID] = Field(None, description="Optional case UUID")
    description: str = Field(..., description="Description of work performed")
    start_time: datetime = Field(..., description="Start ISO date-time")
    end_time: datetime = Field(..., description="End ISO date-time")
    hours: Decimal = Field(..., description="Number of hours logged")
    rate: Decimal = Field(..., description="Hourly rate")
    is_billable: bool = Field(True, description="Whether this time is billable")
    notes: Optional[str] = Field(None, description="Internal notes")


class TimeEntryUpdate(BaseModel):
    time_entry_id: UUID = Field(..., description="Time entry UUID")
    client_id: Optional[UUID] = None
    case_id: Optional[UUID] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    hours: Optional[Decimal] = None
    rate: Optional[Decimal] = None
    is_billable: Optional[bool] = None
    notes: Optional[str] = None


class TimeEntryListRequest(LimitRequest):
    case_id: Optional[UUID] = Field(None, description="Filter by case UUID")
    client_id: Optional[UUID] = Field(None, description="Filter by client UUID")
    lawyer_id: Optional[UUID] = Field(None, description="Filter by lawyer UUID")
    is_billed: Optional[bool] = Field(None, description="Filter by billed status")


class TimeEntryByIdRequest(BaseModel):
    time_entry_id: UUID = Field(..., description="Time entry UUID")


@router.post("/list-time-entries")
async def list_time_entries(
    body: TimeEntryListRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List time entries for the user's firm."""
    entries: List[dict] = await backend_request("GET", "/time-entries/", auth)

    if body.case_id:
        entries = [e for e in entries if e.get("case_id") == str(body.case_id)]
    if body.client_id:
        entries = [e for e in entries if e.get("client_id") == str(body.client_id)]
    if body.lawyer_id:
        entries = [e for e in entries if e.get("lawyer_id") == str(body.lawyer_id)]
    if body.is_billed is not None:
        entries = [e for e in entries if e.get("is_billed") is body.is_billed]

    return entries[: body.limit]


@router.post("/get-time-entry")
async def get_time_entry(
    body: TimeEntryByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get a single time entry by UUID."""
    return await backend_request("GET", f"/time-entries/{body.time_entry_id}", auth)


@router.post("/create-time-entry")
async def create_time_entry(
    body: TimeEntryCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Log billable or non-billable time. Note: backend requires a lawyer profile."""
    return await backend_request(
        "POST", "/time-entries/", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-time-entry")
async def update_time_entry(
    body: TimeEntryUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update an existing time entry."""
    entry_id = body.time_entry_id
    payload = body.model_dump(mode="json", exclude_unset=True)
    payload.pop("time_entry_id", None)
    return await backend_request(
        "PUT", f"/time-entries/{entry_id}", auth, json=payload
    )


@router.post("/delete-time-entry")
async def delete_time_entry(
    body: TimeEntryByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Delete a time entry."""
    result = await backend_request("DELETE", f"/time-entries/{body.time_entry_id}", auth)
    return SuccessResponse(detail=result.get("message") if isinstance(result, dict) else None)
