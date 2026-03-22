"""
Pagination utilities for API responses.
Provides consistent pagination across all list endpoints.
"""

from collections.abc import Sequence
from typing import Any, Generic, TypeVar
from urllib.parse import urlencode

from fastapi import Query, Request
from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Pagination query parameters."""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    per_page: int = Field(default=20, ge=1, le=100, description="Items per page")
    sort_by: str | None = Field(default=None, description="Field to sort by")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$", description="Sort order")

    @property
    def offset(self) -> int:
        """Calculate offset for database query."""
        return (self.page - 1) * self.per_page

    @property
    def limit(self) -> int:
        """Get limit for database query."""
        return self.per_page


class PageInfo(BaseModel):
    """Pagination metadata."""

    page: int = Field(description="Current page number")
    per_page: int = Field(description="Items per page")
    total_items: int = Field(description="Total number of items")
    total_pages: int = Field(description="Total number of pages")
    has_next: bool = Field(description="Whether there is a next page")
    has_prev: bool = Field(description="Whether there is a previous page")


class PageLinks(BaseModel):
    """Pagination navigation links."""

    self: str = Field(description="Current page URL")
    first: str = Field(description="First page URL")
    last: str = Field(description="Last page URL")
    next: str | None = Field(default=None, description="Next page URL")
    prev: str | None = Field(default=None, description="Previous page URL")


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Paginated response wrapper.

    Provides consistent pagination format for all list endpoints.
    """

    data: list[T] = Field(description="Page of results")
    pagination: PageInfo = Field(description="Pagination metadata")
    links: PageLinks = Field(description="Navigation links")


def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: str | None = Query(None, description="Field to sort by"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order"),
) -> PaginationParams:
    """FastAPI dependency for pagination parameters."""
    return PaginationParams(
        page=page,
        per_page=per_page,
        sort_by=sort_by,
        sort_order=sort_order,
    )


def paginate(
    items: Sequence[T],
    total: int,
    params: PaginationParams,
    request: Request,
) -> PaginatedResponse[T]:
    """
    Create a paginated response.

    Args:
        items: Page of items
        total: Total number of items
        params: Pagination parameters
        request: FastAPI request for URL generation

    Returns:
        Paginated response with items, metadata, and links
    """
    total_pages = (total + params.per_page - 1) // params.per_page if total > 0 else 1

    # Build page info
    page_info = PageInfo(
        page=params.page,
        per_page=params.per_page,
        total_items=total,
        total_pages=total_pages,
        has_next=params.page < total_pages,
        has_prev=params.page > 1,
    )

    # Build navigation links
    base_url = str(request.url).split("?")[0]

    def make_url(page: int) -> str:
        query_params = {
            "page": page,
            "per_page": params.per_page,
        }
        if params.sort_by:
            query_params["sort_by"] = params.sort_by
            query_params["sort_order"] = params.sort_order
        return f"{base_url}?{urlencode(query_params)}"

    links = PageLinks(
        self=make_url(params.page),
        first=make_url(1),
        last=make_url(total_pages),
        next=make_url(params.page + 1) if page_info.has_next else None,
        prev=make_url(params.page - 1) if page_info.has_prev else None,
    )

    return PaginatedResponse(
        data=list(items),
        pagination=page_info,
        links=links,
    )


class CursorPaginationParams(BaseModel):
    """Cursor-based pagination for large datasets."""

    cursor: str | None = Field(default=None, description="Pagination cursor")
    limit: int = Field(default=20, ge=1, le=100, description="Number of items")
    direction: str = Field(default="forward", pattern="^(forward|backward)$")


class CursorPageInfo(BaseModel):
    """Cursor pagination metadata."""

    has_next: bool
    has_prev: bool
    next_cursor: str | None = None
    prev_cursor: str | None = None
    total_count: int | None = None  # Optional, expensive for large datasets


class CursorPaginatedResponse(BaseModel, Generic[T]):
    """Cursor-based paginated response."""

    data: list[T]
    pagination: CursorPageInfo


def encode_cursor(value: Any) -> str:
    """Encode a value as a pagination cursor."""
    import base64
    import json

    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode()


def decode_cursor(cursor: str) -> Any:
    """Decode a pagination cursor."""
    import base64
    import json

    try:
        return json.loads(base64.urlsafe_b64decode(cursor.encode()).decode())
    except Exception:
        return None


class FilterParams(BaseModel):
    """Common filter parameters for list endpoints."""

    search: str | None = Field(default=None, description="Search query")
    status: str | None = Field(default=None, description="Filter by status")
    created_after: str | None = Field(
        default=None, description="Filter by creation date (ISO 8601)"
    )
    created_before: str | None = Field(
        default=None, description="Filter by creation date (ISO 8601)"
    )
    updated_after: str | None = Field(default=None, description="Filter by update date (ISO 8601)")
    updated_before: str | None = Field(default=None, description="Filter by update date (ISO 8601)")


def get_filter_params(
    search: str | None = Query(None, description="Search query"),
    status: str | None = Query(None, description="Filter by status"),
    created_after: str | None = Query(None, description="Created after (ISO 8601)"),
    created_before: str | None = Query(None, description="Created before (ISO 8601)"),
) -> FilterParams:
    """FastAPI dependency for filter parameters."""
    return FilterParams(
        search=search,
        status=status,
        created_after=created_after,
        created_before=created_before,
    )
