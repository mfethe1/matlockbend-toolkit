"""
Advanced search and filtering for API queries.
"""

import re
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, Generic, TypeVar

import structlog
from pydantic import BaseModel, Field, field_validator

logger = structlog.get_logger()

T = TypeVar("T")


class FilterOperator(str, Enum):
    """Supported filter operators."""

    EQ = "eq"  # Equal
    NEQ = "neq"  # Not equal
    GT = "gt"  # Greater than
    GTE = "gte"  # Greater than or equal
    LT = "lt"  # Less than
    LTE = "lte"  # Less than or equal
    IN = "in"  # In list
    NIN = "nin"  # Not in list
    CONTAINS = "contains"  # String contains
    STARTS_WITH = "starts_with"  # String starts with
    ENDS_WITH = "ends_with"  # String ends with
    REGEX = "regex"  # Regex match
    IS_NULL = "is_null"  # Is null
    IS_NOT_NULL = "is_not_null"  # Is not null
    BETWEEN = "between"  # Between two values


class SortOrder(str, Enum):
    """Sort order options."""

    ASC = "asc"
    DESC = "desc"


class FilterCondition(BaseModel):
    """A single filter condition."""

    field: str
    operator: FilterOperator = FilterOperator.EQ
    value: Any = None
    case_sensitive: bool = True

    class Config:
        json_schema_extra = {"example": {"field": "status", "operator": "eq", "value": "open"}}


class SortCondition(BaseModel):
    """A single sort condition."""

    field: str
    order: SortOrder = SortOrder.ASC


class SearchQuery(BaseModel):
    """
    Advanced search query specification.

    Supports:
    - Full-text search across multiple fields
    - Field-specific filters with various operators
    - Multi-field sorting
    - Date range filtering
    - Pagination with cursor support
    """

    # Full-text search
    q: str | None = Field(None, description="Full-text search query")
    search_fields: list[str] | None = Field(
        None, description="Fields to search in (default: all searchable fields)"
    )

    # Filters
    filters: list[FilterCondition] = Field(default_factory=list, description="Filter conditions")

    # Sorting
    sort: list[SortCondition] = Field(default_factory=list, description="Sort conditions")

    # Pagination
    page: int = Field(1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")
    cursor: str | None = Field(None, description="Cursor for cursor-based pagination")

    # Date range shortcuts
    date_field: str | None = Field(None, description="Field for date filtering")
    date_from: datetime | None = None
    date_to: datetime | None = None
    date_preset: str | None = Field(
        None,
        description="Date preset: today, yesterday, last_7_days, last_30_days, this_month, last_month",
    )

    # Options
    include_count: bool = Field(True, description="Include total count in response")
    highlight: bool = Field(False, description="Highlight matching text")

    class Config:
        json_schema_extra = {
            "example": {
                "q": "authentication bug",
                "filters": [
                    {"field": "status", "operator": "in", "value": ["open", "in_progress"]},
                    {"field": "priority", "operator": "gte", "value": 3},
                ],
                "sort": [
                    {"field": "priority", "order": "desc"},
                    {"field": "created_at", "order": "desc"},
                ],
                "page": 1,
                "page_size": 20,
                "date_preset": "last_7_days",
            }
        }

    @field_validator("date_preset")
    @classmethod
    def validate_date_preset(cls, v: str | None) -> str | None:
        valid_presets = {
            "today",
            "yesterday",
            "last_7_days",
            "last_30_days",
            "this_week",
            "last_week",
            "this_month",
            "last_month",
            "this_quarter",
            "last_quarter",
            "this_year",
            "last_year",
        }
        if v and v not in valid_presets:
            raise ValueError(f"Invalid date preset. Valid options: {valid_presets}")
        return v


class SearchResult(BaseModel, Generic[T]):
    """Search result with metadata."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
    next_cursor: str | None = None
    query_time_ms: float | None = None
    highlights: dict[str, list[str]] | None = None


class SearchEngine:
    """
    Advanced search engine for querying data.

    Features:
    - Full-text search with relevance scoring
    - Complex filter expressions
    - Multi-field sorting
    - Faceted search
    - Search suggestions
    """

    # Searchable fields per entity type
    SEARCHABLE_FIELDS = {
        "ticket": ["title", "description", "key", "labels", "assignee"],
        "user": ["email", "name", "display_name"],
        "organization": ["name", "slug", "description"],
        "integration": ["name", "type", "status"],
    }

    # Fields that support full-text search
    FULL_TEXT_FIELDS = {
        "ticket": ["title", "description"],
        "user": ["name", "display_name"],
        "organization": ["name", "description"],
    }

    def __init__(self):
        self._query_cache: dict[str, Any] = {}

    def parse_query(self, query: SearchQuery, entity_type: str) -> dict[str, Any]:
        """
        Parse search query into database query specification.

        Args:
            query: Search query
            entity_type: Type of entity being searched

        Returns:
            Database query specification
        """
        spec: dict[str, Any] = {
            "filters": [],
            "sort": [],
            "limit": query.page_size,
            "offset": (query.page - 1) * query.page_size,
        }

        # Process full-text search
        if query.q:
            fields = query.search_fields or self.FULL_TEXT_FIELDS.get(entity_type, [])
            spec["full_text"] = {
                "query": query.q,
                "fields": fields,
            }

        # Process filters
        for filter_cond in query.filters:
            spec["filters"].append(self._parse_filter(filter_cond))

        # Process date range
        if query.date_field:
            date_filters = self._parse_date_range(
                query.date_field,
                query.date_from,
                query.date_to,
                query.date_preset,
            )
            spec["filters"].extend(date_filters)

        # Process sorting
        if query.sort:
            for sort_cond in query.sort:
                spec["sort"].append(
                    {
                        "field": sort_cond.field,
                        "direction": sort_cond.order.value,
                    }
                )
        else:
            # Default sort
            spec["sort"].append({"field": "created_at", "direction": "desc"})

        return spec

    def _parse_filter(self, filter_cond: FilterCondition) -> dict[str, Any]:
        """Parse a single filter condition."""
        op = filter_cond.operator
        field = filter_cond.field
        value = filter_cond.value

        if op == FilterOperator.EQ:
            return {"field": field, "op": "=", "value": value}
        elif op == FilterOperator.NEQ:
            return {"field": field, "op": "!=", "value": value}
        elif op == FilterOperator.GT:
            return {"field": field, "op": ">", "value": value}
        elif op == FilterOperator.GTE:
            return {"field": field, "op": ">=", "value": value}
        elif op == FilterOperator.LT:
            return {"field": field, "op": "<", "value": value}
        elif op == FilterOperator.LTE:
            return {"field": field, "op": "<=", "value": value}
        elif op == FilterOperator.IN:
            return {"field": field, "op": "IN", "value": value}
        elif op == FilterOperator.NIN:
            return {"field": field, "op": "NOT IN", "value": value}
        elif op == FilterOperator.CONTAINS:
            return {"field": field, "op": "LIKE", "value": f"%{value}%"}
        elif op == FilterOperator.STARTS_WITH:
            return {"field": field, "op": "LIKE", "value": f"{value}%"}
        elif op == FilterOperator.ENDS_WITH:
            return {"field": field, "op": "LIKE", "value": f"%{value}"}
        elif op == FilterOperator.REGEX:
            return {"field": field, "op": "REGEX", "value": value}
        elif op == FilterOperator.IS_NULL:
            return {"field": field, "op": "IS NULL", "value": None}
        elif op == FilterOperator.IS_NOT_NULL:
            return {"field": field, "op": "IS NOT NULL", "value": None}
        elif op == FilterOperator.BETWEEN:
            return {"field": field, "op": "BETWEEN", "value": value}
        else:
            raise ValueError(f"Unsupported operator: {op}")

    def _parse_date_range(
        self,
        field: str,
        date_from: datetime | None,
        date_to: datetime | None,
        preset: str | None,
    ) -> list[dict[str, Any]]:
        """Parse date range filters."""
        filters = []
        now = datetime.now(UTC)

        # Apply preset
        if preset:
            date_from, date_to = self._get_date_preset_range(preset, now)

        if date_from:
            filters.append({"field": field, "op": ">=", "value": date_from})
        if date_to:
            filters.append({"field": field, "op": "<=", "value": date_to})

        return filters

    def _get_date_preset_range(
        self,
        preset: str,
        now: datetime,
    ) -> tuple[datetime | None, datetime | None]:
        """Get date range for a preset."""
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        presets = {
            "today": (today_start, now),
            "yesterday": (
                today_start - timedelta(days=1),
                today_start - timedelta(seconds=1),
            ),
            "last_7_days": (today_start - timedelta(days=7), now),
            "last_30_days": (today_start - timedelta(days=30), now),
            "this_week": (
                today_start - timedelta(days=today_start.weekday()),
                now,
            ),
            "last_week": (
                today_start - timedelta(days=today_start.weekday() + 7),
                today_start - timedelta(days=today_start.weekday()) - timedelta(seconds=1),
            ),
            "this_month": (
                today_start.replace(day=1),
                now,
            ),
            "last_month": (
                (today_start.replace(day=1) - timedelta(days=1)).replace(day=1),
                today_start.replace(day=1) - timedelta(seconds=1),
            ),
        }

        return presets.get(preset, (None, None))

    def highlight_matches(
        self,
        text: str,
        query: str,
        tag: str = "mark",
    ) -> str:
        """Highlight matching text in search results."""
        if not query or not text:
            return text

        # Escape regex special chars in query
        escaped_query = re.escape(query)

        # Case-insensitive replacement
        pattern = re.compile(f"({escaped_query})", re.IGNORECASE)
        return pattern.sub(f"<{tag}>\\1</{tag}>", text)

    def get_suggestions(
        self,
        partial_query: str,
        entity_type: str,
        limit: int = 5,
    ) -> list[str]:
        """Get search suggestions based on partial query."""
        # In production, this would query an index or cache
        # of common searches and field values
        suggestions = []

        # Common search patterns
        common_patterns = [
            f"{partial_query} bug",
            f"{partial_query} error",
            f"{partial_query} feature",
            f"status:{partial_query}",
            f"priority:{partial_query}",
        ]

        for pattern in common_patterns:
            if pattern.startswith(partial_query.lower()):
                suggestions.append(pattern)

        return suggestions[:limit]

    def get_facets(
        self,
        query: SearchQuery,
        entity_type: str,
        facet_fields: list[str],
    ) -> dict[str, list[dict[str, Any]]]:
        """
        Get faceted search results.

        Returns counts for each unique value in the specified fields.
        """
        facets = {}

        for field in facet_fields:
            # In production, this would aggregate from database
            facets[field] = [
                {"value": "open", "count": 45},
                {"value": "in_progress", "count": 23},
                {"value": "done", "count": 67},
            ]

        return facets


class QueryBuilder:
    """
    Fluent query builder for constructing search queries.

    Usage:
        query = (
            QueryBuilder()
            .search("authentication bug")
            .filter("status", "in", ["open", "in_progress"])
            .filter("priority", "gte", 3)
            .sort("priority", "desc")
            .sort("created_at", "desc")
            .paginate(page=1, page_size=20)
            .build()
        )
    """

    def __init__(self):
        self._q: str | None = None
        self._search_fields: list[str] | None = None
        self._filters: list[FilterCondition] = []
        self._sort: list[SortCondition] = []
        self._page: int = 1
        self._page_size: int = 20
        self._date_field: str | None = None
        self._date_from: datetime | None = None
        self._date_to: datetime | None = None
        self._date_preset: str | None = None

    def search(self, q: str, fields: list[str] | None = None) -> "QueryBuilder":
        """Set full-text search query."""
        self._q = q
        self._search_fields = fields
        return self

    def filter(
        self,
        field: str,
        operator: str | FilterOperator,
        value: Any = None,
    ) -> "QueryBuilder":
        """Add a filter condition."""
        if isinstance(operator, str):
            operator = FilterOperator(operator)
        self._filters.append(
            FilterCondition(
                field=field,
                operator=operator,
                value=value,
            )
        )
        return self

    def where(self, field: str, value: Any) -> "QueryBuilder":
        """Shorthand for equality filter."""
        return self.filter(field, FilterOperator.EQ, value)

    def where_in(self, field: str, values: list[Any]) -> "QueryBuilder":
        """Shorthand for IN filter."""
        return self.filter(field, FilterOperator.IN, values)

    def sort(self, field: str, order: str = "asc") -> "QueryBuilder":
        """Add sort condition."""
        self._sort.append(
            SortCondition(
                field=field,
                order=SortOrder(order),
            )
        )
        return self

    def paginate(self, page: int = 1, page_size: int = 20) -> "QueryBuilder":
        """Set pagination."""
        self._page = page
        self._page_size = page_size
        return self

    def date_range(
        self,
        field: str,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        preset: str | None = None,
    ) -> "QueryBuilder":
        """Set date range filter."""
        self._date_field = field
        self._date_from = from_date
        self._date_to = to_date
        self._date_preset = preset
        return self

    def build(self) -> SearchQuery:
        """Build the search query."""
        return SearchQuery(
            q=self._q,
            search_fields=self._search_fields,
            filters=self._filters,
            sort=self._sort,
            page=self._page,
            page_size=self._page_size,
            date_field=self._date_field,
            date_from=self._date_from,
            date_to=self._date_to,
            date_preset=self._date_preset,
        )


# Global search engine instance
search_engine = SearchEngine()
