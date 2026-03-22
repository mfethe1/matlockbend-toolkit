"""
WebSocket connection management for real-time updates.
Supports multiple channels, authentication, and broadcasting.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import WebSocket, WebSocketDisconnect

from jiraflow.realtime.events import Event

logger = structlog.get_logger()


class Connection:
    """Individual WebSocket connection with metadata."""

    def __init__(
        self,
        websocket: WebSocket,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
        subscriptions: set[str] | None = None,
    ):
        self.websocket = websocket
        self.user_id = user_id
        self.organization_id = organization_id
        self.subscriptions = subscriptions or set()
        self.connected_at = datetime.now(UTC)
        self.last_ping = datetime.now(UTC)

    async def send(self, data: dict[str, Any]) -> bool:
        """Send data to this connection."""
        try:
            await self.websocket.send_json(data)
            return True
        except Exception as e:
            logger.warning("websocket_send_failed", error=str(e))
            return False

    async def send_event(self, event: Event) -> bool:
        """Send an event to this connection."""
        return await self.send(event.model_dump(mode="json"))

    def is_subscribed(self, channel: str) -> bool:
        """Check if connection is subscribed to a channel."""
        return channel in self.subscriptions or "*" in self.subscriptions


class ConnectionManager:
    """
    Manages WebSocket connections with channel-based pub/sub.

    Channels:
    - org:{org_id} - Organization-level events
    - user:{user_id} - User-specific events
    - ticket:{ticket_id} - Ticket-specific events
    - project:{project_key} - Project-level events
    - agent:{agent_id} - Agent task events
    """

    def __init__(self):
        self._connections: dict[str, Connection] = {}  # connection_id -> Connection
        self._channels: dict[str, set[str]] = {}  # channel -> set of connection_ids
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
    ) -> str:
        """
        Accept a new WebSocket connection.

        Returns:
            Connection ID for tracking
        """
        await websocket.accept()

        connection_id = f"{id(websocket)}_{datetime.now(UTC).timestamp()}"
        connection = Connection(
            websocket=websocket,
            user_id=user_id,
            organization_id=organization_id,
        )

        async with self._lock:
            self._connections[connection_id] = connection

            # Auto-subscribe to user and org channels
            if user_id:
                await self._subscribe(connection_id, f"user:{user_id}")
            if organization_id:
                await self._subscribe(connection_id, f"org:{organization_id}")

        logger.info(
            "websocket_connected",
            connection_id=connection_id,
            user_id=str(user_id) if user_id else None,
        )

        return connection_id

    async def disconnect(self, connection_id: str) -> None:
        """Remove a connection."""
        async with self._lock:
            if connection_id in self._connections:
                connection = self._connections.pop(connection_id)

                # Remove from all channels
                for channel in list(connection.subscriptions):
                    await self._unsubscribe(connection_id, channel)

                logger.info("websocket_disconnected", connection_id=connection_id)

    async def _subscribe(self, connection_id: str, channel: str) -> None:
        """Subscribe a connection to a channel (internal, lock held)."""
        if channel not in self._channels:
            self._channels[channel] = set()

        self._channels[channel].add(connection_id)

        if connection_id in self._connections:
            self._connections[connection_id].subscriptions.add(channel)

    async def _unsubscribe(self, connection_id: str, channel: str) -> None:
        """Unsubscribe a connection from a channel (internal, lock held)."""
        if channel in self._channels:
            self._channels[channel].discard(connection_id)
            if not self._channels[channel]:
                del self._channels[channel]

        if connection_id in self._connections:
            self._connections[connection_id].subscriptions.discard(channel)

    async def subscribe(self, connection_id: str, channels: list[str]) -> None:
        """Subscribe a connection to multiple channels."""
        async with self._lock:
            for channel in channels:
                await self._subscribe(connection_id, channel)

        logger.debug(
            "websocket_subscribed",
            connection_id=connection_id,
            channels=channels,
        )

    async def unsubscribe(self, connection_id: str, channels: list[str]) -> None:
        """Unsubscribe a connection from multiple channels."""
        async with self._lock:
            for channel in channels:
                await self._unsubscribe(connection_id, channel)

    async def broadcast(self, event: Event, channel: str | None = None) -> int:
        """
        Broadcast an event to subscribers.

        Args:
            event: Event to broadcast
            channel: Specific channel (or broadcast to all if None)

        Returns:
            Number of connections that received the event
        """
        sent_count = 0
        failed_connections = []

        async with self._lock:
            if channel:
                connection_ids = self._channels.get(channel, set()).copy()
            else:
                connection_ids = set(self._connections.keys())

        for connection_id in connection_ids:
            connection = self._connections.get(connection_id)
            if connection:
                success = await connection.send_event(event)
                if success:
                    sent_count += 1
                else:
                    failed_connections.append(connection_id)

        # Clean up failed connections
        for connection_id in failed_connections:
            await self.disconnect(connection_id)

        logger.debug(
            "websocket_broadcast",
            event_type=event.type.value,
            channel=channel,
            sent_count=sent_count,
        )

        return sent_count

    async def send_to_user(self, user_id: UUID, event: Event) -> bool:
        """Send an event to a specific user."""
        return await self.broadcast(event, f"user:{user_id}") > 0

    async def send_to_organization(self, org_id: UUID, event: Event) -> bool:
        """Send an event to all users in an organization."""
        return await self.broadcast(event, f"org:{org_id}") > 0

    async def send_to_ticket(self, ticket_id: str, event: Event) -> bool:
        """Send an event to users watching a ticket."""
        return await self.broadcast(event, f"ticket:{ticket_id}") > 0

    def get_stats(self) -> dict[str, Any]:
        """Get connection statistics."""
        return {
            "total_connections": len(self._connections),
            "total_channels": len(self._channels),
            "channels": {
                channel: len(connection_ids) for channel, connection_ids in self._channels.items()
            },
        }


class WebSocketManager:
    """
    High-level WebSocket manager with message handling.

    Handles:
    - Connection lifecycle
    - Message routing
    - Heartbeat/ping
    - Reconnection support
    """

    def __init__(self):
        self.connections = ConnectionManager()
        self._message_handlers: dict[str, Callable] = {}

    def on_message(self, message_type: str):
        """Decorator to register a message handler."""

        def decorator(func: Callable):
            self._message_handlers[message_type] = func
            return func

        return decorator

    async def handle_connection(
        self,
        websocket: WebSocket,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
    ) -> None:
        """
        Handle a WebSocket connection lifecycle.

        Usage:
            @app.websocket("/ws")
            async def websocket_endpoint(websocket: WebSocket):
                await websocket_manager.handle_connection(
                    websocket,
                    user_id=get_user_from_token(...),
                )
        """
        connection_id = await self.connections.connect(
            websocket,
            user_id=user_id,
            organization_id=organization_id,
        )

        try:
            # Send connection confirmation
            await websocket.send_json(
                {
                    "type": "connected",
                    "connection_id": connection_id,
                    "timestamp": datetime.now(UTC).isoformat(),
                }
            )

            # Message loop
            while True:
                try:
                    data = await asyncio.wait_for(
                        websocket.receive_json(),
                        timeout=60.0,  # Ping timeout
                    )
                    await self._handle_message(connection_id, data)
                except TimeoutError:
                    # Send ping
                    await websocket.send_json({"type": "ping"})

        except WebSocketDisconnect:
            pass
        except Exception as e:
            logger.error("websocket_error", error=str(e))
        finally:
            await self.connections.disconnect(connection_id)

    async def _handle_message(
        self,
        connection_id: str,
        data: dict[str, Any],
    ) -> None:
        """Process an incoming message."""
        message_type = data.get("type", "")

        if message_type == "pong":
            # Update last ping time
            connection = self.connections._connections.get(connection_id)
            if connection:
                connection.last_ping = datetime.now(UTC)

        elif message_type == "subscribe":
            channels = data.get("channels", [])
            await self.connections.subscribe(connection_id, channels)

        elif message_type == "unsubscribe":
            channels = data.get("channels", [])
            await self.connections.unsubscribe(connection_id, channels)

        elif message_type in self._message_handlers:
            handler = self._message_handlers[message_type]
            await handler(connection_id, data)

        else:
            logger.warning(
                "websocket_unknown_message",
                connection_id=connection_id,
                message_type=message_type,
            )

    async def emit(self, event: Event, channel: str | None = None) -> int:
        """Emit an event to subscribers."""
        return await self.connections.broadcast(event, channel)


# Global WebSocket manager instance
websocket_manager = WebSocketManager()
