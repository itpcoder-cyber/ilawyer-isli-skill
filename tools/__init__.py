"""Tool routers for ilawyer-isli-skill."""

from fastapi import APIRouter

from tools import clients, cases, appointments, time_entries, invoices, law_firms, staff, summary


def register_routers(app_router: APIRouter) -> None:
    """Attach all domain tool routers to the main app router."""
    app_router.include_router(clients.router)
    app_router.include_router(cases.router)
    app_router.include_router(appointments.router)
    app_router.include_router(time_entries.router)
    app_router.include_router(invoices.router)
    app_router.include_router(law_firms.router)
    app_router.include_router(staff.router)
    app_router.include_router(summary.router)
