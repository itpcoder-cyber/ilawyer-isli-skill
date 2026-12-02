"""ISLI tools wrapping the /api/appointments backend endpoints."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, SuccessResponse, fuzzy_search

router = APIRouter(tags=["appointments"])


class AppointmentCreate(BaseModel):
    title: str = Field(..., description="Appointment title")
    start_time: datetime = Field(..., description="Start ISO date-time")
    end_time: datetime = Field(..., description="End ISO date-time")
    lawyer_id: UUID = Field(..., description="Assigned lawyer UUID")
    client_id: Optional[UUID] = Field(None, description="Optional linked client UUID")
    case_id: Optional[UUID] = Field(None, description="Optional linked case UUID")
    description: Optional[str] = Field(None, description="Detailed description")
    location: Optional[str] = Field(None, description="Physical or virtual location")
    is_virtual: bool = Field(False, description="Whether this is a virtual meeting")
    meeting_type: Optional[str] = Field(None, description="VIRTUAL_CALL | PHONE_CALL | VIDEO_CALL")
    meeting_link: Optional[str] = Field(None, description="Meeting URL")
    type: Optional[str] = Field("CLIENT_MEETING", description="CLIENT_MEETING | COURT | INTERNAL")
    notes: Optional[str] = Field(None, description="Internal notes")
    status: Optional[str] = Field("SCHEDULED", description="SCHEDULED | COMPLETED | CANCELLED")
    is_billable: bool = Field(False, description="Whether this appointment is billable")
    billable_amount: Optional[Decimal] = Field(None, description="Billable amount if billable")


class AppointmentUpdate(BaseModel):
    appointment_id: UUID = Field(..., description="Appointment UUID")
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    location: Optional[str] = None
    is_virtual: Optional[bool] = None
    meeting_type: Optional[str] = None
    meeting_link: Optional[str] = None
    type: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    is_billable: Optional[bool] = None
    billable_amount: Optional[Decimal] = None
    lawyer_id: Optional[UUID] = None
    client_id: Optional[UUID] = None
    case_id: Optional[UUID] = None


class AppointmentListRequest(LimitRequest):
    lawyer_id: Optional[UUID] = Field(None, description="Filter by lawyer UUID")
    start_date: Optional[str] = Field(None, description="Filter from this ISO date (inclusive)")
    end_date: Optional[str] = Field(None, description="Filter up to this ISO date (inclusive)")


class AppointmentSearchRequest(LimitRequest):
    query: str = Field(..., description="Free-text query against title, description, or location")


class AppointmentByIdRequest(BaseModel):
    appointment_id: UUID = Field(..., description="Appointment UUID")


@router.post("/list-appointments")
async def list_appointments(
    body: AppointmentListRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List appointments for the user's firm, optionally filtered by lawyer and date range."""
    params = {}
    appointments: List[dict] = await backend_request("GET", "/appointments/", auth, params=params)

    if body.lawyer_id:
        appointments = [a for a in appointments if a.get("lawyer_id") == str(body.lawyer_id)]

    if body.start_date or body.end_date:

        def in_range(appt: dict) -> bool:
            start = appt.get("start_time")
            if not start:
                return False
            if body.start_date and start < body.start_date:
                return False
            if body.end_date and start > body.end_date:
                return False
            return True

        appointments = [a for a in appointments if in_range(a)]

    return appointments[: body.limit]


@router.post("/search-appointments")
async def search_appointments(
    body: AppointmentSearchRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Search appointments by free-text."""
    appointments: List[dict] = await backend_request("GET", "/appointments/", auth)
    results = fuzzy_search(
        appointments,
        body.query,
        ["title", "description", "location", "notes"],
    )
    return results[: body.limit]


@router.post("/get-appointment")
async def get_appointment(
    body: AppointmentByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get a single appointment by UUID."""
    return await backend_request("GET", f"/appointments/{body.appointment_id}", auth)


@router.post("/create-appointment")
async def create_appointment(
    body: AppointmentCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new appointment."""
    return await backend_request(
        "POST", "/appointments/", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-appointment")
async def update_appointment(
    body: AppointmentUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update an existing appointment."""
    appointment_id = body.appointment_id
    payload = body.model_dump(mode="json", exclude_unset=True)
    payload.pop("appointment_id", None)
    return await backend_request(
        "PUT", f"/appointments/{appointment_id}", auth, json=payload
    )


@router.post("/delete-appointment")
async def delete_appointment(
    body: AppointmentByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Delete an appointment."""
    result = await backend_request("DELETE", f"/appointments/{body.appointment_id}", auth)
    return SuccessResponse(detail=result.get("message") if isinstance(result, dict) else None)
