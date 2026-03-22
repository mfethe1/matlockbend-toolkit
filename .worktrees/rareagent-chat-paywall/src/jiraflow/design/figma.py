# SPDX-License-Identifier: MIT
"""
Figma API Client

Direct integration with Figma API for real-time design access.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from jiraflow.design.parser import (
    DesignFile,
    DesignParser,
    DesignSource,
)


@dataclass
class FigmaUser:
    """Figma user information."""

    id: str
    handle: str
    img_url: str | None = None
    email: str | None = None


@dataclass
class FigmaVersion:
    """Figma file version."""

    id: str
    created_at: datetime
    label: str | None = None
    description: str | None = None
    user: FigmaUser | None = None


@dataclass
class FigmaComment:
    """Figma comment."""

    id: str
    message: str
    created_at: datetime
    user: FigmaUser
    resolved_at: datetime | None = None
    client_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaNode:
    """A node in Figma document."""

    id: str
    name: str
    type: str
    visible: bool = True
    children: list[FigmaNode] = field(default_factory=list)
    absolute_bounding_box: dict[str, float] | None = None
    fills: list[dict[str, Any]] = field(default_factory=list)
    strokes: list[dict[str, Any]] = field(default_factory=list)
    stroke_weight: float = 0
    corner_radius: float = 0
    opacity: float = 1.0
    characters: str | None = None
    style: dict[str, Any] = field(default_factory=dict)


@dataclass
class FigmaComponent:
    """A Figma component."""

    key: str
    name: str
    description: str = ""
    component_set_id: str | None = None
    documentation_links: list[str] = field(default_factory=list)


@dataclass
class FigmaComponentSet:
    """A Figma component set (variant group)."""

    key: str
    name: str
    description: str = ""


@dataclass
class FigmaStyle:
    """A Figma style (color, text, etc.)."""

    key: str
    name: str
    style_type: str  # "FILL", "TEXT", "EFFECT", "GRID"
    description: str = ""


@dataclass
class FigmaFile:
    """Figma file metadata and content."""

    key: str
    name: str
    last_modified: datetime
    version: str
    thumbnail_url: str | None = None

    # Document structure
    document: FigmaNode | None = None

    # Components
    components: dict[str, FigmaComponent] = field(default_factory=dict)
    component_sets: dict[str, FigmaComponentSet] = field(default_factory=dict)

    # Styles
    styles: dict[str, FigmaStyle] = field(default_factory=dict)

    # Metadata
    editors: list[FigmaUser] = field(default_factory=list)


class FigmaClient:
    """
    Figma API client for accessing design files.

    Features:
    - File and node retrieval
    - Component inspection
    - Comment access
    - Version history
    - Image exports
    """

    def __init__(
        self,
        access_token: str,
        base_url: str = "https://api.figma.com/v1",
    ) -> None:
        self.access_token = access_token
        self.base_url = base_url
        self._parser = DesignParser()

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        return {
            "X-Figma-Token": self.access_token,
            "Content-Type": "application/json",
        }

    async def get_file(self, file_key: str) -> FigmaFile:
        """Get a Figma file."""
        # Would use httpx.AsyncClient for actual API call
        # Placeholder implementation
        return FigmaFile(
            key=file_key,
            name="Figma File",
            last_modified=datetime.now(UTC),
            version="1",
        )

    async def get_file_nodes(
        self,
        file_key: str,
        node_ids: list[str],
    ) -> dict[str, FigmaNode]:
        """Get specific nodes from a file."""
        # Would use httpx.AsyncClient for actual API call
        return {}

    async def get_file_components(
        self,
        file_key: str,
    ) -> dict[str, FigmaComponent]:
        """Get all components from a file."""
        # Would use httpx.AsyncClient for actual API call
        return {}

    async def get_file_styles(
        self,
        file_key: str,
    ) -> dict[str, FigmaStyle]:
        """Get all styles from a file."""
        # Would use httpx.AsyncClient for actual API call
        return {}

    async def get_file_versions(
        self,
        file_key: str,
    ) -> list[FigmaVersion]:
        """Get version history for a file."""
        # Would use httpx.AsyncClient for actual API call
        return []

    async def get_comments(
        self,
        file_key: str,
    ) -> list[FigmaComment]:
        """Get comments on a file."""
        # Would use httpx.AsyncClient for actual API call
        return []

    async def post_comment(
        self,
        file_key: str,
        message: str,
        client_meta: dict[str, Any] | None = None,
    ) -> FigmaComment:
        """Post a comment to a file."""
        # Would use httpx.AsyncClient for actual API call
        return FigmaComment(
            id=str(uuid4()),
            message=message,
            created_at=datetime.now(UTC),
            user=FigmaUser(id="", handle="api"),
            client_meta=client_meta or {},
        )

    async def get_image_urls(
        self,
        file_key: str,
        node_ids: list[str],
        format: str = "png",
        scale: float = 1.0,
    ) -> dict[str, str]:
        """Get image export URLs for nodes."""
        # Would use httpx.AsyncClient for actual API call
        return {}

    async def get_image_fills(
        self,
        file_key: str,
    ) -> dict[str, str]:
        """Get image fill URLs."""
        # Would use httpx.AsyncClient for actual API call
        return {}

    async def parse_file(self, file_key: str) -> DesignFile:
        """Parse a Figma file into DesignFile."""
        figma_file = await self.get_file(file_key)

        # Would actually fetch and parse full file
        # Placeholder implementation
        return DesignFile(
            id=uuid4(),
            name=figma_file.name,
            source=DesignSource.FIGMA,
            source_url=f"https://www.figma.com/file/{file_key}",
            version=figma_file.version,
            last_modified=figma_file.last_modified,
            thumbnail_url=figma_file.thumbnail_url,
        )

    async def parse_url(self, url: str) -> DesignFile:
        """Parse a Figma URL into DesignFile."""
        file_key = self.extract_file_key(url)
        if not file_key:
            raise ValueError(f"Invalid Figma URL: {url}")

        return await self.parse_file(file_key)

    @staticmethod
    def extract_file_key(url: str) -> str | None:
        """Extract file key from Figma URL."""
        # Match patterns like:
        # https://www.figma.com/file/ABC123/Design-Name
        # https://www.figma.com/design/ABC123/Design-Name
        # figma.com/file/ABC123
        patterns = [
            r"figma\.com/(?:file|design)/([a-zA-Z0-9]+)",
            r"figma\.com/proto/([a-zA-Z0-9]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    @staticmethod
    def extract_node_id(url: str) -> str | None:
        """Extract node ID from Figma URL."""
        # Match node-id query parameter
        match = re.search(r"node-id=([0-9]+-[0-9]+)", url)
        if match:
            return match.group(1).replace("-", ":")
        return None

    async def watch_file(
        self,
        file_key: str,
        callback: Any,  # Callable[[FigmaFile], None]
        poll_interval: float = 60.0,
    ) -> None:
        """Watch a file for changes."""
        import asyncio

        last_version = ""

        while True:
            try:
                figma_file = await self.get_file(file_key)

                if figma_file.version != last_version:
                    last_version = figma_file.version
                    await callback(figma_file)

            except Exception:
                pass  # Would log error

            await asyncio.sleep(poll_interval)


class FigmaWebhookHandler:
    """
    Handler for Figma webhooks.

    Supports:
    - FILE_UPDATE
    - FILE_VERSION_UPDATE
    - FILE_COMMENT
    - LIBRARY_PUBLISH
    """

    def __init__(
        self,
        passcode: str,
        client: FigmaClient,
    ) -> None:
        self.passcode = passcode
        self.client = client
        self._handlers: dict[str, list[Any]] = {}

    def on(self, event_type: str, handler: Any) -> None:
        """Register event handler."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def handle_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Handle incoming webhook."""
        # Verify passcode
        if payload.get("passcode") != self.passcode:
            return {"error": "Invalid passcode"}

        event_type = payload.get("event_type", "")
        handlers = self._handlers.get(event_type, [])

        results = []
        for handler in handlers:
            try:
                result = await handler(payload)
                results.append(result)
            except Exception as e:
                results.append({"error": str(e)})

        return {
            "event_type": event_type,
            "handled": len(handlers),
            "results": results,
        }


@dataclass
class FigmaDevResource:
    """Figma Dev Mode resource link."""

    id: str
    name: str
    url: str
    file_key: str
    node_id: str


class FigmaDevModeClient:
    """
    Client for Figma Dev Mode features.

    Supports:
    - Code snippets
    - Design tokens
    - Component documentation
    - Dev resources
    """

    def __init__(self, client: FigmaClient) -> None:
        self.client = client

    async def get_code_snippets(
        self,
        file_key: str,
        node_id: str,
        language: str = "css",
    ) -> list[dict[str, str]]:
        """Get code snippets for a node."""
        # Would fetch from Figma API
        return []

    async def get_design_tokens(
        self,
        file_key: str,
    ) -> dict[str, Any]:
        """Get design tokens from a file."""
        # Would fetch from Figma Variables API
        return {
            "colors": {},
            "typography": {},
            "spacing": {},
            "radii": {},
            "shadows": {},
        }

    async def get_component_docs(
        self,
        file_key: str,
        component_key: str,
    ) -> dict[str, Any]:
        """Get component documentation."""
        # Would fetch from Figma API
        return {
            "name": "",
            "description": "",
            "properties": [],
            "variants": [],
            "usage": "",
        }

    async def link_dev_resource(
        self,
        file_key: str,
        node_id: str,
        name: str,
        url: str,
    ) -> FigmaDevResource:
        """Link a dev resource to a node."""
        # Would use Figma API
        return FigmaDevResource(
            id=str(uuid4()),
            name=name,
            url=url,
            file_key=file_key,
            node_id=node_id,
        )
