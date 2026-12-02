"""ISLI tools wrapping the /api/cases backend endpoints."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, fuzzy_search

router = APIRouter(tags=["cases"])


class CaseCreate(BaseModel):
    title: str = Field(..., description="Case / matter title")
    case_number: str = Field(..., description="Firm-internal case number")
    description: Optional[str] = Field(None, description="Detailed description")
    court_case_number: Optional[str] = Field(None, description="Court-assigned case number")
    status: Optional[str] = Field("OPEN", description="OPEN | CLOSED | ONHOLD")
    type: Optional[str] = Field("CIVIL", description="Case type such as CIVIL, CRIMINAL, COMMERCIAL")
    estimated_value: Optional[Decimal] = Field(None, description="Estimated monetary value")
    notes: Optional[str] = Field(None, description="Internal notes")
    opposing_party: Optional[str] = Field(None, description="Opposing party name")
    opposing_counsel: Optional[str] = Field(None, description="Opposing counsel name")
    next_hearing_date: Optional[datetime] = Field(None, description="Next scheduled hearing")
    is_urgent: bool = Field(False, description="Flag urgent matters")
    parent_case_id: Optional[UUID] = Field(None, description="Parent case UUID")
    jurisdiction_id: UUID = Field(..., description="Jurisdiction UUID")
    lawyer_id: UUID = Field(..., description="Assigned lawyer UUID")
    client_ids: List[UUID] = Field(default_factory=list, description="Clients linked to the case")


class CaseUpdate(BaseModel):
    case_id: UUID = Field(..., description="Case UUID")
    title: Optional[str] = None
    description: Optional[str] = None
    case_number: Optional[str] = None
    court_case_number: Optional[str] = None
    status: Optional[str] = None
    type: Optional[str] = None
    estimated_value: Optional[Decimal] = None
    notes: Optional[str] = None
    opposing_party: Optional[str] = None
    opposing_counsel: Optional[str] = None
    next_hearing_date: Optional[datetime] = None
    is_urgent: Optional[bool] = None
    parent_case_id: Optional[UUID] = None
    jurisdiction_id: Optional[UUID] = None
    lawyer_id: Optional[UUID] = None
    client_ids: Optional[List[UUID]] = None


class CaseSearchRequest(LimitRequest):
    query: str = Field(..., description="Free-text query against title, case number, opposing party, etc.")
    status: Optional[str] = Field(None, description="Optional status filter")


class CaseByIdRequest(BaseModel):
    case_id: UUID = Field(..., description="Case UUID")


@router.post("/search-cases")
async def search_cases(
    body: CaseSearchRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Search cases in the user's firm."""
    cases: List[dict] = await backend_request("GET", "/cases/", auth)
    if body.status:
        cases = [c for c in cases if c.get("status", "").upper() == body.status.upper()]
    results = fuzzy_search(
        cases,
        body.query,
        [
            "title",
            "case_number",
            "court_case_number",
            "opposing_party",
            "opposing_counsel",
            "description",
        ],
    )
    return results[: body.limit]


@router.post("/list-cases")
async def list_cases(
    body: LimitRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List cases for the user's firm."""
    cases: List[dict] = await backend_request("GET", "/cases/", auth)
    return cases[: body.limit]


@router.post("/get-case")
async def get_case(
    body: CaseByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get a single case including linked clients."""
    return await backend_request("GET", f"/cases/{body.case_id}", auth)


@router.post("/create-case")
async def create_case(
    body: CaseCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new legal case / matter."""
    return await backend_request(
        "POST", "/cases/", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/update-case")
async def update_case(
    body: CaseUpdate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Update an existing case."""
    case_id = body.case_id
    payload = body.model_dump(mode="json", exclude_unset=True)
    payload.pop("case_id", None)
    return await backend_request("PUT", f"/cases/{case_id}", auth, json=payload)
