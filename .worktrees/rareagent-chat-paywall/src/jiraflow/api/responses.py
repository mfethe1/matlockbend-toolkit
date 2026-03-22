"""
Standardized API response envelopes for consistent client experience.
"""

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ResponseMeta(BaseModel):
    """Metadata included in all API responses."""

    request_id: str | None = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "v1"
    deprecation_warning: str | None = None


class PaginationMeta(BaseModel):
    """Pagination metadata for list responses."""

    page: int = 1
    page_size: int = 20
    total_items: int = 0
    total_pages: int = 0
    has_next: bool = False
    has_previous: bool = False
    next_cursor: str | None = None
    previous_cursor: str | None = None


class APIResponse(BaseModel, Generic[T]):
    """
    Standard API response envelope.

    All API responses follow this structure for consistency:
    - success: Whether the request succeeded
    - data: The actual response data
    - meta: Request metadata
    - errors: Any error details (if success=False)
    """

    success: bool = True
    data: T | None = None
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    errors: list[dict[str, Any]] | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "data": {"id": "123", "name": "Example"},
                "meta": {
                    "request_id": "req_abc123",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "version": "v1",
                },
                "errors": None,
            }
        }
    )


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Paginated API response for list endpoints.

    Includes pagination metadata for easy navigation.
    """

    success: bool = True
    data: list[T] = Field(default_factory=list)
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    pagination: PaginationMeta = Field(default_factory=PaginationMeta)
    errors: list[dict[str, Any]] | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "data": [{"id": "1"}, {"id": "2"}],
                "meta": {
                    "request_id": "req_abc123",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "version": "v1",
                },
                "pagination": {
                    "page": 1,
                    "page_size": 20,
                    "total_items": 100,
                    "total_pages": 5,
                    "has_next": True,
                    "has_previous": False,
                },
                "errors": None,
            }
        }
    )


class ErrorDetail(BaseModel):
    """Detailed error information."""

    code: str
    message: str
    field: str | None = None
    details: dict[str, Any] | None = None
    help_url: str | None = None


class ErrorResponse(BaseModel):
    """
    Standard error response.

    Provides detailed, actionable error information.
    """

    success: bool = False
    data: None = None
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    errors: list[ErrorDetail] = Field(default_factory=list)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": False,
                "data": None,
                "meta": {
                    "request_id": "req_abc123",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "version": "v1",
                },
                "errors": [
                    {
                        "code": "VALIDATION_ERROR",
                        "message": "Email format is invalid",
                        "field": "email",
                        "help_url": "https://docs.jiraflow.ai/errors/validation",
                    }
                ],
            }
        }
    )


class CreatedResponse(BaseModel, Generic[T]):
    """Response for resource creation."""

    success: bool = True
    data: T
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    location: str | None = None  # URL of created resource


class DeletedResponse(BaseModel):
    """Response for resource deletion."""

    success: bool = True
    data: dict[str, Any] = Field(default_factory=lambda: {"deleted": True})
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    deleted_id: str | None = None


class BatchResultItem(BaseModel, Generic[T]):
    """Result for a single item in batch operation."""

    index: int
    success: bool
    data: T | None = None
    error: ErrorDetail | None = None


class BatchResponse(BaseModel, Generic[T]):
    """
    Response for batch/bulk operations.

    Returns individual results for each item in the batch.
    """

    success: bool = True
    data: list[BatchResultItem[T]] = Field(default_factory=list)
    meta: ResponseMeta = Field(default_factory=ResponseMeta)
    summary: dict[str, int] = Field(default_factory=dict)

    @property
    def succeeded_count(self) -> int:
        return sum(1 for item in self.data if item.success)

    @property
    def failed_count(self) -> int:
        return sum(1 for item in self.data if not item.success)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "data": [
                    {"index": 0, "success": True, "data": {"id": "1"}},
                    {
                        "index": 1,
                        "success": False,
                        "error": {"code": "DUPLICATE", "message": "Already exists"},
                    },
                ],
                "meta": {"request_id": "req_abc123"},
                "summary": {"total": 2, "succeeded": 1, "failed": 1},
            }
        }
    )


# Helper functions for creating responses


def ok(data: T, request_id: str | None = None) -> APIResponse[T]:
    """Create a successful response."""
    return APIResponse(
        success=True,
        data=data,
        meta=ResponseMeta(request_id=request_id),
    )


def created(
    data: T, location: str | None = None, request_id: str | None = None
) -> CreatedResponse[T]:
    """Create a 201 Created response."""
    return CreatedResponse(
        data=data,
        location=location,
        meta=ResponseMeta(request_id=request_id),
    )


def deleted(resource_id: str, request_id: str | None = None) -> DeletedResponse:
    """Create a deletion response."""
    return DeletedResponse(
        deleted_id=resource_id,
        meta=ResponseMeta(request_id=request_id),
    )


def error(
    code: str,
    message: str,
    field: str | None = None,
    status_code: int = 400,
    request_id: str | None = None,
) -> ErrorResponse:
    """Create an error response."""
    return ErrorResponse(
        meta=ResponseMeta(request_id=request_id),
        errors=[
            ErrorDetail(
                code=code,
                message=message,
                field=field,
            )
        ],
    )


def paginated(
    items: list[T],
    page: int,
    page_size: int,
    total: int,
    request_id: str | None = None,
) -> PaginatedResponse[T]:
    """Create a paginated response."""
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0

    return PaginatedResponse(
        data=items,
        meta=ResponseMeta(request_id=request_id),
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        ),
    )


def batch_result(
    results: list[tuple[int, bool, T | None, ErrorDetail | None]],
    request_id: str | None = None,
) -> BatchResponse[T]:
    """Create a batch operation response."""
    items = [
        BatchResultItem(index=idx, success=success, data=data, error=err)
        for idx, success, data, err in results
    ]

    succeeded = sum(1 for item in items if item.success)
    failed = len(items) - succeeded

    return BatchResponse(
        data=items,
        meta=ResponseMeta(request_id=request_id),
        summary={
            "total": len(items),
            "succeeded": succeeded,
            "failed": failed,
        },
    )
