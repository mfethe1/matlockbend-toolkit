"""
JiraFlow Python SDK Client

High-level client for the JiraFlow API.
"""

from typing import Any

import httpx

from jiraflow.exceptions import (
    AuthenticationError,
    JiraFlowError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from jiraflow.models import (
    AgentRun,
    BatchJob,
    Organization,
    Ticket,
    TriageResult,
    UsageSummary,
)


class TriageAPI:
    """Triage API operations."""
    
    def __init__(self, client: "JiraFlowClient"):
        self._client = client
    
    def analyze(
        self,
        ticket_id: str,
        *,
        summary: str | None = None,
        description: str | None = None,
    ) -> TriageResult:
        """
        Analyze and triage a ticket.
        
        Args:
            ticket_id: Jira ticket ID
            summary: Optional summary (fetched from Jira if not provided)
            description: Optional description
            
        Returns:
            Triage result with score and recommendations
        """
        data = {"ticket_id": ticket_id}
        if summary:
            data["summary"] = summary
        if description:
            data["description"] = description
        
        response = self._client._request("POST", "/triage", json=data)
        return TriageResult(**response)
    
    def batch(
        self,
        *,
        limit: int = 100,
        concurrency: int = 5,
        dry_run: bool = False,
    ) -> BatchJob:
        """
        Start batch triage for backlog tickets.
        
        Args:
            limit: Maximum tickets to process
            concurrency: Parallel workers
            dry_run: Preview without processing
            
        Returns:
            Batch job details
        """
        response = self._client._request(
            "POST",
            "/batch/triage",
            json={
                "limit": limit,
                "concurrency": concurrency,
                "dry_run": dry_run,
            },
        )
        return BatchJob(**response)


class AgentsAPI:
    """Agents API operations."""
    
    def __init__(self, client: "JiraFlowClient"):
        self._client = client
    
    def dispatch(
        self,
        ticket_id: str,
        *,
        force: bool = False,
        model: str | None = None,
    ) -> AgentRun:
        """
        Dispatch an AI agent for a ticket.
        
        Args:
            ticket_id: Jira ticket ID
            force: Force dispatch even if not automation-ready
            model: Optional AI model override
            
        Returns:
            Agent run details
        """
        data = {"ticket_id": ticket_id, "force": force}
        if model:
            data["model"] = model
        
        response = self._client._request("POST", "/agents/dispatch", json=data)
        return AgentRun(**response)
    
    def get(self, run_id: str) -> AgentRun:
        """Get agent run status."""
        response = self._client._request("GET", f"/agents/runs/{run_id}")
        return AgentRun(**response)
    
    def list(
        self,
        *,
        status: str | None = None,
        limit: int = 20,
    ) -> list[AgentRun]:
        """List agent runs."""
        params = {"limit": limit}
        if status:
            params["status"] = status
        
        response = self._client._request("GET", "/agents/runs", params=params)
        return [AgentRun(**r) for r in response]
    
    def cancel(self, run_id: str) -> bool:
        """Cancel an agent run."""
        self._client._request("POST", f"/agents/runs/{run_id}/cancel")
        return True


class TicketsAPI:
    """Tickets API operations."""
    
    def __init__(self, client: "JiraFlowClient"):
        self._client = client
    
    def get(self, ticket_id: str) -> Ticket:
        """Get a ticket by ID."""
        response = self._client._request("GET", f"/tickets/{ticket_id}")
        return Ticket(**response)
    
    def list(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Ticket]:
        """List tickets with filtering."""
        params = {"limit": limit, "offset": offset}
        if status:
            params["status"] = status
        if priority:
            params["priority"] = priority
        if assignee:
            params["assignee"] = assignee
        
        response = self._client._request("GET", "/tickets", params=params)
        return [Ticket(**t) for t in response.get("tickets", [])]
    
    def update(
        self,
        ticket_id: str,
        *,
        status: str | None = None,
        priority: str | None = None,
        assignee: str | None = None,
        labels: list[str] | None = None,
    ) -> Ticket:
        """Update a ticket."""
        data = {}
        if status:
            data["status"] = status
        if priority:
            data["priority"] = priority
        if assignee:
            data["assignee"] = assignee
        if labels:
            data["labels"] = labels
        
        response = self._client._request("PATCH", f"/tickets/{ticket_id}", json=data)
        return Ticket(**response)


class ReportsAPI:
    """Reports API operations."""
    
    def __init__(self, client: "JiraFlowClient"):
        self._client = client
    
    def generate(
        self,
        report_type: str,
        *,
        format: str = "json",
    ) -> dict[str, Any]:
        """Generate a report on-demand."""
        response = self._client._request(
            "POST",
            "/reports/generate",
            json={"report_type": report_type, "format": format},
        )
        return response


class JiraFlowClient:
    """
    JiraFlow API Client.
    
    Args:
        api_key: API key for authentication
        base_url: API base URL (default: https://api.jiraflow.dev)
        timeout: Request timeout in seconds
    
    Usage:
        client = JiraFlowClient(api_key="your-api-key")
        result = client.triage.analyze("PROJ-123")
    """
    
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.jiraflow.dev",
        timeout: float = 60.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        
        self._http = httpx.Client(
            base_url=f"{self.base_url}/api/v1",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "jiraflow-python/1.0.0",
            },
            timeout=timeout,
        )
        
        # Initialize API namespaces
        self.triage = TriageAPI(self)
        self.agents = AgentsAPI(self)
        self.tickets = TicketsAPI(self)
        self.reports = ReportsAPI(self)
    
    def _request(
        self,
        method: str,
        path: str,
        **kwargs,
    ) -> dict[str, Any]:
        """Make an API request."""
        try:
            response = self._http.request(method, path, **kwargs)
            
            if response.status_code == 401:
                raise AuthenticationError("Invalid or expired API key")
            
            if response.status_code == 404:
                raise NotFoundError(f"Resource not found: {path}")
            
            if response.status_code == 422:
                data = response.json()
                raise ValidationError(data.get("detail", "Validation error"))
            
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "60")
                raise RateLimitError(f"Rate limit exceeded. Retry after {retry_after}s")
            
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPStatusError as e:
            raise JiraFlowError(f"API error: {e}") from e
    
    def close(self) -> None:
        """Close the HTTP client."""
        self._http.close()
    
    def __enter__(self) -> "JiraFlowClient":
        return self
    
    def __exit__(self, *args) -> None:
        self.close()
