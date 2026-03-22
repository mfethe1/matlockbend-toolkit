"""
JiraFlow API client.
"""

import time
from typing import Any, TypeVar

import httpx

from jiraflow.sdk.exceptions import (
    AuthenticationError,
    AuthorizationError,
    JiraFlowError,
    NotFoundError,
    RateLimitError,
    ServerError,
    ValidationError,
)

T = TypeVar("T")


class BaseResource:
    """Base class for API resources."""

    def __init__(self, client: "JiraFlowClient"):
        self._client = client

    def _get(self, path: str, **params) -> dict[str, Any]:
        return self._client._request("GET", path, params=params)

    def _post(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._client._request("POST", path, json=data)

    def _put(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._client._request("PUT", path, json=data)

    def _patch(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._client._request("PATCH", path, json=data)

    def _delete(self, path: str) -> dict[str, Any]:
        return self._client._request("DELETE", path)


class TicketsResource(BaseResource):
    """Tickets API resource."""

    def list(
        self,
        status: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """List tickets with optional filters."""
        params = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if priority:
            params["priority"] = priority
        if assignee:
            params["assignee"] = assignee
        return self._get("/tickets", **params)

    def get(self, ticket_id: str) -> dict[str, Any]:
        """Get a single ticket by ID."""
        return self._get(f"/tickets/{ticket_id}")

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a new ticket."""
        return self._post("/tickets", data)

    def update(self, ticket_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update a ticket."""
        return self._patch(f"/tickets/{ticket_id}", data)

    def delete(self, ticket_id: str) -> dict[str, Any]:
        """Delete a ticket."""
        return self._delete(f"/tickets/{ticket_id}")

    def transition(self, ticket_id: str, status: str, comment: str | None = None) -> dict[str, Any]:
        """Transition ticket to new status."""
        return self._post(
            f"/tickets/{ticket_id}/transition",
            {
                "status": status,
                "comment": comment,
            },
        )

    def add_comment(self, ticket_id: str, body: str) -> dict[str, Any]:
        """Add a comment to a ticket."""
        return self._post(f"/tickets/{ticket_id}/comments", {"body": body})

    def search(self, query: str, **filters) -> dict[str, Any]:
        """Search tickets."""
        return self._post("/tickets/search", {"q": query, **filters})


class TriageResource(BaseResource):
    """Triage API resource."""

    def analyze(self, ticket_id: str) -> dict[str, Any]:
        """Analyze a ticket and return triage results."""
        return self._post(f"/triage/{ticket_id}")

    def batch_analyze(self, ticket_ids: list[str]) -> dict[str, Any]:
        """Analyze multiple tickets."""
        return self._post("/triage/batch", {"ticket_ids": ticket_ids})

    def get_result(self, ticket_id: str) -> dict[str, Any]:
        """Get existing triage result for a ticket."""
        return self._get(f"/triage/{ticket_id}")

    def get_recommendations(self, ticket_id: str) -> dict[str, Any]:
        """Get AI recommendations for a ticket."""
        return self._get(f"/triage/{ticket_id}/recommendations")


class OrganizationsResource(BaseResource):
    """Organizations API resource."""

    def list(self, page: int = 1, page_size: int = 20) -> dict[str, Any]:
        """List organizations."""
        return self._get("/organizations", page=page, page_size=page_size)

    def get(self, org_id: str) -> dict[str, Any]:
        """Get organization by ID."""
        return self._get(f"/organizations/{org_id}")

    def create(self, name: str, slug: str, **kwargs) -> dict[str, Any]:
        """Create a new organization."""
        return self._post("/organizations", {"name": name, "slug": slug, **kwargs})

    def update(self, org_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update an organization."""
        return self._patch(f"/organizations/{org_id}", data)

    def delete(self, org_id: str) -> dict[str, Any]:
        """Delete an organization."""
        return self._delete(f"/organizations/{org_id}")

    def get_members(self, org_id: str) -> dict[str, Any]:
        """Get organization members."""
        return self._get(f"/organizations/{org_id}/members")

    def add_member(self, org_id: str, user_id: str, role: str = "member") -> dict[str, Any]:
        """Add a member to organization."""
        return self._post(
            f"/organizations/{org_id}/members",
            {
                "user_id": user_id,
                "role": role,
            },
        )

    def remove_member(self, org_id: str, user_id: str) -> dict[str, Any]:
        """Remove a member from organization."""
        return self._delete(f"/organizations/{org_id}/members/{user_id}")


class IntegrationsResource(BaseResource):
    """Integrations API resource."""

    def list(self, org_id: str) -> dict[str, Any]:
        """List integrations for an organization."""
        return self._get(f"/organizations/{org_id}/integrations")

    def get(self, org_id: str, integration_id: str) -> dict[str, Any]:
        """Get integration details."""
        return self._get(f"/organizations/{org_id}/integrations/{integration_id}")

    def create(self, org_id: str, integration_type: str, config: dict[str, Any]) -> dict[str, Any]:
        """Create a new integration."""
        return self._post(
            f"/organizations/{org_id}/integrations",
            {
                "type": integration_type,
                "config": config,
            },
        )

    def update(self, org_id: str, integration_id: str, config: dict[str, Any]) -> dict[str, Any]:
        """Update integration configuration."""
        return self._patch(
            f"/organizations/{org_id}/integrations/{integration_id}",
            {
                "config": config,
            },
        )

    def delete(self, org_id: str, integration_id: str) -> dict[str, Any]:
        """Delete an integration."""
        return self._delete(f"/organizations/{org_id}/integrations/{integration_id}")

    def test(self, org_id: str, integration_id: str) -> dict[str, Any]:
        """Test integration connectivity."""
        return self._post(f"/organizations/{org_id}/integrations/{integration_id}/test")


class BillingResource(BaseResource):
    """Billing API resource."""

    def get_subscription(self, org_id: str) -> dict[str, Any]:
        """Get subscription details."""
        return self._get(f"/organizations/{org_id}/billing/subscription")

    def get_usage(self, org_id: str) -> dict[str, Any]:
        """Get usage metrics."""
        return self._get(f"/organizations/{org_id}/billing/usage")

    def get_invoices(self, org_id: str) -> dict[str, Any]:
        """Get invoices."""
        return self._get(f"/organizations/{org_id}/billing/invoices")

    def create_checkout(self, org_id: str, plan_id: str) -> dict[str, Any]:
        """Create checkout session for plan."""
        return self._post(
            f"/organizations/{org_id}/billing/checkout",
            {
                "plan_id": plan_id,
            },
        )

    def get_portal_url(self, org_id: str) -> dict[str, Any]:
        """Get billing portal URL."""
        return self._get(f"/organizations/{org_id}/billing/portal")


class AnalyticsResource(BaseResource):
    """Analytics API resource."""

    def get_dashboard(self, org_id: str, period: str = "30d") -> dict[str, Any]:
        """Get dashboard analytics."""
        return self._get(f"/organizations/{org_id}/analytics/dashboard", period=period)

    def get_metrics(self, org_id: str, metrics: list[str], period: str = "30d") -> dict[str, Any]:
        """Get specific metrics."""
        return self._post(
            f"/organizations/{org_id}/analytics/metrics",
            {
                "metrics": metrics,
                "period": period,
            },
        )

    def get_trends(self, org_id: str, metric: str, period: str = "30d") -> dict[str, Any]:
        """Get metric trends over time."""
        return self._get(f"/organizations/{org_id}/analytics/trends/{metric}", period=period)


class BulkResource(BaseResource):
    """Bulk operations API resource."""

    def update_tickets(self, updates: list[dict[str, Any]]) -> dict[str, Any]:
        """Bulk update tickets."""
        return self._post("/bulk/tickets/update", {"tickets": updates})

    def triage_tickets(self, ticket_ids: list[str]) -> dict[str, Any]:
        """Bulk triage tickets."""
        return self._post("/bulk/tickets/triage", {"ticket_ids": ticket_ids})

    def assign_tickets(self, assignments: list[dict[str, str]]) -> dict[str, Any]:
        """Bulk assign tickets."""
        return self._post("/bulk/tickets/assign", {"assignments": assignments})

    def transition_tickets(self, ticket_ids: list[str], status: str) -> dict[str, Any]:
        """Bulk transition ticket status."""
        return self._post(
            "/bulk/tickets/transition",
            {
                "ticket_ids": ticket_ids,
                "target_status": status,
            },
        )


class JiraFlowClient:
    """
    JiraFlow API client.

    Usage:
        client = JiraFlowClient(api_key="your_api_key")

        # Access resources
        tickets = client.tickets.list(status="open")
        triage = client.triage.analyze("PROJ-123")
    """

    DEFAULT_BASE_URL = "https://api.jiraflow.ai"
    DEFAULT_TIMEOUT = 30.0
    DEFAULT_API_VERSION = "v1"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
        api_version: str | None = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """
        Initialize JiraFlow client.

        Args:
            api_key: API key for authentication
            base_url: Base URL for API (default: https://api.jiraflow.ai)
            timeout: Request timeout in seconds (default: 30)
            api_version: API version (default: v1)
            max_retries: Maximum number of retries for failed requests
            retry_delay: Delay between retries in seconds
        """
        self._api_key = api_key
        self._base_url = base_url or self.DEFAULT_BASE_URL
        self._timeout = timeout or self.DEFAULT_TIMEOUT
        self._api_version = api_version or self.DEFAULT_API_VERSION
        self._max_retries = max_retries
        self._retry_delay = retry_delay

        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=self._timeout,
            headers=self._build_headers(),
        )

        # Initialize resources
        self.tickets = TicketsResource(self)
        self.triage = TriageResource(self)
        self.organizations = OrganizationsResource(self)
        self.integrations = IntegrationsResource(self)
        self.billing = BillingResource(self)
        self.analytics = AnalyticsResource(self)
        self.bulk = BulkResource(self)

    def _build_headers(self) -> dict[str, str]:
        """Build default request headers."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-API-Version": self._api_version,
            "User-Agent": "jiraflow-sdk-python/1.0.0",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make an API request."""
        url = f"/api/{self._api_version}{path}"

        retries = 0
        last_error: Exception | None = None

        while retries <= self._max_retries:
            try:
                response = self._client.request(
                    method,
                    url,
                    params=params,
                    json=json,
                )

                # Handle response
                if response.status_code >= 200 and response.status_code < 300:
                    return response.json()

                # Handle errors
                self._handle_error_response(response)

            except httpx.TimeoutException:
                last_error = TimeoutError("Request timed out")
            except httpx.ConnectError:
                last_error = ConnectionError("Failed to connect to API")
            except JiraFlowError:
                raise
            except Exception as e:
                last_error = JiraFlowError(str(e))

            # Retry logic
            retries += 1
            if retries <= self._max_retries:
                time.sleep(self._retry_delay * retries)

        raise last_error or JiraFlowError("Request failed")

    def _handle_error_response(self, response: httpx.Response) -> None:
        """Handle error responses."""
        try:
            error_data = response.json()
        except Exception:
            error_data = {"message": response.text}

        message = error_data.get("message") or error_data.get("detail", "Unknown error")
        error_code = error_data.get("code")

        if response.status_code == 401:
            raise AuthenticationError(message, error_code=error_code)
        elif response.status_code == 403:
            raise AuthorizationError(message, error_code=error_code)
        elif response.status_code == 404:
            raise NotFoundError(message, error_code=error_code)
        elif response.status_code == 422 or response.status_code == 400:
            field_errors = error_data.get("errors", {})
            raise ValidationError(
                message,
                status_code=response.status_code,
                error_code=error_code,
                field_errors=field_errors,
            )
        elif response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitError(
                message,
                retry_after=int(retry_after) if retry_after else None,
                error_code=error_code,
            )
        elif response.status_code >= 500:
            raise ServerError(
                message,
                status_code=response.status_code,
                error_code=error_code,
            )
        else:
            raise JiraFlowError(
                message,
                status_code=response.status_code,
                error_code=error_code,
            )

    def close(self) -> None:
        """Close the client connection."""
        self._client.close()

    def __enter__(self) -> "JiraFlowClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()
