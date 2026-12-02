"""Shared Pydantic models and helpers used across tool modules."""

from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ByIdRequest(BaseModel):
    """Generic request that identifies a single entity by UUID."""

    id: UUID = Field(..., description="Entity UUID")


class LimitRequest(BaseModel):
    """Mixin that adds an optional result limit."""

    limit: int = Field(20, ge=1, le=200, description="Maximum records to return")


class SuccessResponse(BaseModel):
    """Generic success wrapper for delete/update operations."""

    success: bool = True
    detail: Optional[str] = None
    data: Optional[Any] = None


def fuzzy_search(items: List[Dict[str, Any]], query: str, fields: List[str]) -> List[Dict[str, Any]]:
    """Filter a list of dicts by a case-insensitive substring over selected fields."""
    needle = query.lower().strip()
    if not needle:
        return items

    results: List[Dict[str, Any]] = []
    for item in items:
        haystack = " ".join(
            str(item.get(field, "")).lower() for field in fields if field in item
        )
        if needle in haystack:
            results.append(item)
    return results
