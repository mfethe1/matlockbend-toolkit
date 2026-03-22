"""
API versioning middleware for backward compatibility.
"""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import structlog
from fastapi import HTTPException, Request, Response, status
from fastapi.routing import APIRoute
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger()


# Version configuration
SUPPORTED_VERSIONS = ["v1", "v2"]
DEFAULT_VERSION = "v1"
LATEST_VERSION = "v1"

# Deprecation schedule
DEPRECATION_SCHEDULE = {
    # "v1": datetime(2025, 6, 1),  # Example: v1 deprecated on June 1, 2025
}

# Version-specific transformations
VERSION_TRANSFORMS = {
    # "v1": {"field_renames": {"old_name": "new_name"}},
}


class APIVersion:
    """Represents an API version with comparison support."""

    def __init__(self, version: str):
        self.original = version
        self.normalized = self._normalize(version)
        self.major, self.minor = self._parse(self.normalized)

    def _normalize(self, version: str) -> str:
        """Normalize version string."""
        version = version.lower().strip()
        if not version.startswith("v"):
            version = f"v{version}"
        return version

    def _parse(self, version: str) -> tuple[int, int]:
        """Parse version into major.minor components."""
        match = re.match(r"v(\d+)(?:\.(\d+))?", version)
        if match:
            major = int(match.group(1))
            minor = int(match.group(2)) if match.group(2) else 0
            return major, minor
        return 1, 0

    def __eq__(self, other: object) -> bool:
        if isinstance(other, APIVersion):
            return self.major == other.major and self.minor == other.minor
        return False

    def __lt__(self, other: "APIVersion") -> bool:
        if self.major != other.major:
            return self.major < other.major
        return self.minor < other.minor

    def __le__(self, other: "APIVersion") -> bool:
        return self == other or self < other

    def __str__(self) -> str:
        return self.normalized


class VersioningMiddleware(BaseHTTPMiddleware):
    """
    API versioning middleware.

    Supports version detection from:
    - URL path: /api/v1/resource
    - Header: X-API-Version: v1
    - Query parameter: ?api_version=v1

    Priority: URL > Header > Query > Default
    """

    def __init__(
        self,
        app,
        default_version: str = DEFAULT_VERSION,
        supported_versions: list[str] | None = None,
        version_header: str = "X-API-Version",
        version_query_param: str = "api_version",
    ):
        super().__init__(app)
        self._default_version = default_version
        self._supported_versions = supported_versions or SUPPORTED_VERSIONS
        self._version_header = version_header
        self._version_query_param = version_query_param

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Extract and validate API version."""
        # Extract version
        version = self._extract_version(request)

        # Validate version
        if version not in self._supported_versions:
            logger.warning(
                "unsupported_api_version",
                requested=version,
                supported=self._supported_versions,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "UNSUPPORTED_VERSION",
                    "message": f"API version '{version}' is not supported",
                    "supported_versions": self._supported_versions,
                    "latest_version": LATEST_VERSION,
                },
            )

        # Store version in request state
        request.state.api_version = version

        # Check deprecation
        deprecation_date = DEPRECATION_SCHEDULE.get(version)
        deprecation_warning = None

        if deprecation_date:
            if datetime.now(UTC) > deprecation_date:
                deprecation_warning = f"API version {version} is deprecated and will be removed soon. Please migrate to {LATEST_VERSION}."
            else:
                deprecation_warning = f"API version {version} will be deprecated on {deprecation_date.strftime('%Y-%m-%d')}. Please plan migration to {LATEST_VERSION}."

        if deprecation_warning:
            request.state.deprecation_warning = deprecation_warning
            logger.info("deprecated_version_used", version=version)

        # Process request
        response = await call_next(request)

        # Add version headers to response
        response.headers["X-API-Version"] = version
        response.headers["X-API-Latest-Version"] = LATEST_VERSION

        if deprecation_warning:
            response.headers["X-API-Deprecation-Warning"] = deprecation_warning
            response.headers["Sunset"] = deprecation_date.strftime("%a, %d %b %Y %H:%M:%S GMT")

        return response

    def _extract_version(self, request: Request) -> str:
        """Extract API version from request."""
        # 1. Check URL path
        path_version = self._extract_from_path(request.url.path)
        if path_version:
            return path_version

        # 2. Check header
        header_version = request.headers.get(self._version_header)
        if header_version and header_version in self._supported_versions:
            return header_version

        # 3. Check query parameter
        query_version = request.query_params.get(self._version_query_param)
        if query_version and query_version in self._supported_versions:
            return query_version

        # 4. Default
        return self._default_version

    def _extract_from_path(self, path: str) -> str | None:
        """Extract version from URL path."""
        match = re.search(r"/api/(v\d+)/", path)
        if match:
            version = match.group(1)
            if version in self._supported_versions:
                return version
        return None


class VersionedAPIRoute(APIRoute):
    """
    Custom route class for version-aware endpoints.

    Allows defining version-specific behavior per endpoint.
    """

    def __init__(
        self,
        *args,
        min_version: str | None = None,
        max_version: str | None = None,
        deprecated_in: str | None = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.min_version = APIVersion(min_version) if min_version else None
        self.max_version = APIVersion(max_version) if max_version else None
        self.deprecated_in = APIVersion(deprecated_in) if deprecated_in else None


def version_router(
    min_version: str | None = None,
    max_version: str | None = None,
    deprecated_in: str | None = None,
):
    """
    Decorator for version-specific routes.

    Usage:
        @router.get("/users", **version_router(min_version="v1"))
        async def get_users():
            ...
    """
    return {
        "route_class": VersionedAPIRoute,
        "min_version": min_version,
        "max_version": max_version,
        "deprecated_in": deprecated_in,
    }


class ResponseTransformer:
    """
    Transform responses for backward compatibility.

    Applies version-specific transformations to maintain
    compatibility with older API versions.
    """

    def __init__(self, transforms: dict[str, dict] | None = None):
        self._transforms = transforms or VERSION_TRANSFORMS

    def transform(
        self,
        data: dict[str, Any],
        from_version: str,
        to_version: str,
    ) -> dict[str, Any]:
        """
        Transform data between versions.

        Args:
            data: Response data to transform
            from_version: Current/source version
            to_version: Target version

        Returns:
            Transformed data
        """
        if from_version == to_version:
            return data

        # Get transformations for target version
        transforms = self._transforms.get(to_version, {})

        # Apply field renames
        field_renames = transforms.get("field_renames", {})
        for old_name, new_name in field_renames.items():
            if new_name in data:
                data[old_name] = data.pop(new_name)

        # Apply field removals (fields not in old version)
        field_removals = transforms.get("field_removals", [])
        for field in field_removals:
            data.pop(field, None)

        # Apply custom transforms
        custom_transform = transforms.get("custom")
        if callable(custom_transform):
            data = custom_transform(data)

        return data

    def transform_list(
        self,
        items: list[dict[str, Any]],
        from_version: str,
        to_version: str,
    ) -> list[dict[str, Any]]:
        """Transform a list of items."""
        return [self.transform(item, from_version, to_version) for item in items]


def get_request_version(request: Request) -> str:
    """Get the API version from the current request."""
    return getattr(request.state, "api_version", DEFAULT_VERSION)


def get_deprecation_warning(request: Request) -> str | None:
    """Get any deprecation warning for the current request."""
    return getattr(request.state, "deprecation_warning", None)


# Version comparison helpers


def is_version_at_least(request: Request, version: str) -> bool:
    """Check if request version is at least the specified version."""
    request_version = APIVersion(get_request_version(request))
    target_version = APIVersion(version)
    return request_version >= target_version


def is_version_below(request: Request, version: str) -> bool:
    """Check if request version is below the specified version."""
    request_version = APIVersion(get_request_version(request))
    target_version = APIVersion(version)
    return request_version < target_version


# Global transformer instance
response_transformer = ResponseTransformer()
