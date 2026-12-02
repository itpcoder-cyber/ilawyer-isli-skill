"""Cross-cutting summary tool that aggregates firm status from multiple endpoints."""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from pydantic import BaseModel
from fastapi import APIRouter, Depends

from auth import IsliAuth, get_isli_auth
from backend_client import backend_request

router = APIRouter(tags=["summary"])


class SummaryRequest(BaseModel):
    """Empty request body for the firm-status summary tool."""

    pass


@router.post("/summarize-firm-status")
async def summarize_firm_status(
    _body: SummaryRequest,
    auth: IsliAuth = Depends(get_isli_auth),
):
    """Return a concise firm snapshot: counts, urgent cases, upcoming appointments, overdue invoices."""
    clients, cases, appointments, invoices, time_entries = await asyncio.gather(
        backend_request("GET", "/clients/", auth),
        backend_request("GET", "/cases/", auth),
        backend_request("GET", "/appointments/", auth),
        backend_request("GET", "/invoices/", auth),
        backend_request("GET", "/time-entries/", auth),
    )

    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)
    now = utc_now.isoformat()
    upcoming_cutoff = (utc_now + timedelta(days=7)).isoformat()

    urgent_cases = [c for c in cases if c.get("is_urgent")]
    open_cases = [c for c in cases if c.get("status", "").upper() == "OPEN"]

    upcoming_appointments = [
        a
        for a in appointments
        if a.get("start_time") and a["start_time"] >= now and a["start_time"] <= upcoming_cutoff
    ]
    upcoming_appointments.sort(key=lambda a: a.get("start_time", ""))

    total_outstanding = sum(
        float(i.get("total_amount", 0) or 0) - float(i.get("paid_amount", 0) or 0)
        for i in invoices
    )
    overdue_invoices = [
        i
        for i in invoices
        if i.get("due_date") and i["due_date"] < now
        and float(i.get("total_amount", 0) or 0) > float(i.get("paid_amount", 0) or 0)
    ]

    unbilled_time = [
        e for e in time_entries if e.get("is_billable") and not e.get("is_billed")
    ]
    unbilled_hours = sum(float(e.get("hours", 0) or 0) for e in unbilled_time)
    unbilled_value = sum(float(e.get("amount", 0) or 0) for e in unbilled_time)

    return {
        "generated_at": now,
        "counts": {
            "clients": len(clients),
            "cases": len(cases),
            "open_cases": len(open_cases),
            "appointments": len(appointments),
            "invoices": len(invoices),
            "time_entries": len(time_entries),
        },
        "urgent_cases": urgent_cases[:10],
        "upcoming_appointments": upcoming_appointments[:10],
        "financials": {
            "total_outstanding": round(total_outstanding, 2),
            "overdue_invoice_count": len(overdue_invoices),
            "overdue_invoices": overdue_invoices[:10],
            "unbilled_hours": round(unbilled_hours, 2),
            "unbilled_value": round(unbilled_value, 2),
        },
    }
