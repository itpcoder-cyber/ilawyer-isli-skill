"""ISLI tools wrapping the /api/invoices backend endpoints."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request
from tools.common import LimitRequest, SuccessResponse

router = APIRouter(tags=["invoices"])


class InvoiceItemCreate(BaseModel):
    description: str = Field(..., description="Line item description")
    quantity: Decimal = Field(Decimal("1.0"), description="Quantity")
    unit_price: Decimal = Field(..., description="Unit price")
    tax_rate: Decimal = Field(Decimal("0.0"), description="Tax rate as a decimal, e.g. 0.20 for 20%")
    item_code: Optional[str] = Field(None, description="Optional item code")
    item_type: str = Field("SERVICE", description="SERVICE | EXPENSE | TIME | DISCOUNT")
    time_entry_id: Optional[UUID] = Field(None, description="Optional linked time entry UUID")


class InvoiceCreate(BaseModel):
    client_id: UUID = Field(..., description="Client UUID to bill")
    case_id: Optional[UUID] = Field(None, description="Optional case UUID")
    invoice_number: str = Field(..., description="Unique firm invoice number")
    issue_date: datetime = Field(..., description="Issue ISO date-time")
    due_date: datetime = Field(..., description="Due ISO date-time")
    notes: Optional[str] = Field(None, description="Invoice notes")
    items: List[InvoiceItemCreate] = Field(..., min_length=1, description="Invoice line items")


class PaymentCreate(BaseModel):
    invoice_id: UUID = Field(..., description="Invoice UUID")
    amount: Decimal = Field(..., description="Payment amount")
    payment_date: datetime = Field(..., description="Payment ISO date-time")
    method: str = Field("TRANSFER", description="CASH | CARD | TRANSFER | CHECK")
    reference_number: Optional[str] = Field(None, description="Reference / check number")
    notes: Optional[str] = Field(None, description="Payment notes")


class InvoiceListRequest(LimitRequest):
    client_id: Optional[UUID] = Field(None, description="Filter by client UUID")
    case_id: Optional[UUID] = Field(None, description="Filter by case UUID")
    status: Optional[str] = Field(None, description="Optional status filter such as DRAFT | SENT | PAID | OVERDUE | VOID")


class InvoiceByIdRequest(BaseModel):
    invoice_id: UUID = Field(..., description="Invoice UUID")


@router.post("/list-invoices")
async def list_invoices(
    body: InvoiceListRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """List invoices for the user's firm."""
    invoices: List[dict] = await backend_request("GET", "/invoices/", auth)

    if body.client_id:
        invoices = [i for i in invoices if i.get("client_id") == str(body.client_id)]
    if body.case_id:
        invoices = [i for i in invoices if i.get("case_id") == str(body.case_id)]
    if body.status:
        invoices = [i for i in invoices if i.get("status", "").upper() == body.status.upper()]

    return invoices[: body.limit]


@router.post("/get-invoice")
async def get_invoice(
    body: InvoiceByIdRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Get a single invoice including totals and status."""
    return await backend_request("GET", f"/invoices/{body.invoice_id}", auth)


@router.post("/create-invoice")
async def create_invoice(
    body: InvoiceCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Create a new invoice with line items."""
    return await backend_request(
        "POST", "/invoices/", auth, json=body.model_dump(mode="json", exclude_unset=True)
    )


@router.post("/apply-payment")
async def apply_payment(
    body: PaymentCreate,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Record a payment against an invoice."""
    return await backend_request(
        "POST",
        f"/invoices/{body.invoice_id}/payments",
        auth,
        json=body.model_dump(mode="json", exclude_unset=True),
    )
