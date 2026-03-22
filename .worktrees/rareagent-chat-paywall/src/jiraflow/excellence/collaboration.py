"""
Real-Time Collaboration System.

Presence awareness, live cursors, collaborative editing,
document sharing, and team activity feeds.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    """Timezone-aware UTC 'now' for safe datetime arithmetic."""
    return datetime.now(UTC)

# =============================================================================
# Enums
# =============================================================================


class PresenceStatus(str, Enum):
    """User presence status."""

    ONLINE = "online"
    AWAY = "away"
    BUSY = "busy"
    DO_NOT_DISTURB = "do_not_disturb"
    OFFLINE = "offline"


class ActivityType(str, Enum):
    """Activity types."""

    VIEWING = "viewing"
    EDITING = "editing"
    COMMENTING = "commenting"
    REVIEWING = "reviewing"
    TYPING = "typing"
    IDLE = "idle"


class DocumentType(str, Enum):
    """Collaborative document types."""

    TICKET = "ticket"
    DOCUMENT = "document"
    CODE_FILE = "code_file"
    WHITEBOARD = "whiteboard"
    SPRINT_BOARD = "sprint_board"
    DASHBOARD = "dashboard"


class OperationType(str, Enum):
    """Collaborative operation types."""

    INSERT = "insert"
    DELETE = "delete"
    UPDATE = "update"
    MOVE = "move"
    FORMAT = "format"


class ConflictResolution(str, Enum):
    """Conflict resolution strategies."""

    LAST_WRITE_WINS = "last_write_wins"
    FIRST_WRITE_WINS = "first_write_wins"
    MERGE = "merge"
    MANUAL = "manual"


# =============================================================================
# Models
# =============================================================================


class CursorPosition(BaseModel):
    """User cursor position."""

    line: int = 0
    column: int = 0
    selection_start: int | None = None
    selection_end: int | None = None
    element_id: str = ""


class UserPresence(BaseModel):
    """User presence information."""

    user_id: str
    username: str
    avatar_url: str = ""
    status: PresenceStatus = PresenceStatus.ONLINE
    status_message: str = ""
    current_document: str = ""
    current_activity: ActivityType = ActivityType.IDLE
    cursor_position: CursorPosition | None = None
    cursor_color: str = "#3B82F6"
    last_active: datetime = Field(default_factory=utcnow)
    last_heartbeat: datetime = Field(default_factory=utcnow)
    device_info: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def is_active(self, timeout_seconds: int = 300) -> bool:
        """Check if user is considered active."""
        return (datetime.now(UTC) - self.last_heartbeat).total_seconds() < timeout_seconds


class CollaborativeSession(BaseModel):
    """Collaborative editing session."""

    session_id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    document_type: DocumentType
    participants: list[str] = Field(default_factory=list)
    active_editors: list[str] = Field(default_factory=list)
    version: int = 0
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    is_locked: bool = False
    lock_holder: str = ""
    settings: dict[str, Any] = Field(default_factory=dict)


class Operation(BaseModel):
    """Collaborative operation (for OT/CRDT)."""

    operation_id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    user_id: str
    operation_type: OperationType
    position: int = 0
    content: str = ""
    length: int = 0
    attributes: dict[str, Any] = Field(default_factory=dict)
    base_version: int = 0
    timestamp: datetime = Field(default_factory=utcnow)
    is_applied: bool = False


class DocumentState(BaseModel):
    """Document state snapshot."""

    document_id: str
    version: int = 0
    content: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    last_modified_by: str = ""
    last_modified_at: datetime = Field(default_factory=utcnow)
    checksum: str = ""


class Conflict(BaseModel):
    """Edit conflict."""

    conflict_id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    operations: list[Operation] = Field(default_factory=list)
    resolved: bool = False
    resolution: ConflictResolution | None = None
    resolved_by: str = ""
    resolved_at: datetime | None = None


class Comment(BaseModel):
    """Document comment."""

    comment_id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    user_id: str
    content: str
    position: int | None = None  # Character position
    selection_start: int | None = None
    selection_end: int | None = None
    parent_id: str | None = None  # For replies
    reactions: dict[str, list[str]] = Field(default_factory=dict)  # emoji -> user_ids
    is_resolved: bool = False
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class ActivityFeedItem(BaseModel):
    """Activity feed item."""

    item_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    activity_type: str
    target_type: str
    target_id: str
    target_title: str = ""
    description: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=utcnow)


# =============================================================================
# Presence Manager
# =============================================================================


EventHandler = Callable[[str, dict[str, Any]], Awaitable[None]]


@dataclass
class PresenceManager:
    """Manages user presence."""

    presence_data: dict[str, UserPresence] = field(default_factory=dict)
    document_viewers: dict[str, set[str]] = field(default_factory=dict)  # doc_id -> user_ids
    event_handlers: list[EventHandler] = field(default_factory=list)
    heartbeat_timeout: int = 60  # seconds

    async def update_presence(
        self,
        user_id: str,
        username: str,
        status: PresenceStatus = PresenceStatus.ONLINE,
        **kwargs: Any,
    ) -> UserPresence:
        """Update user presence."""
        if user_id in self.presence_data:
            presence = self.presence_data[user_id]
            presence.status = status
            presence.last_heartbeat = datetime.now(UTC)
            for key, value in kwargs.items():
                if hasattr(presence, key):
                    setattr(presence, key, value)
        else:
            presence = UserPresence(
                user_id=user_id,
                username=username,
                status=status,
                **kwargs,
            )
            self.presence_data[user_id] = presence

        await self._emit_event(
            "presence_updated",
            {
                "user_id": user_id,
                "status": status.value,
            },
        )

        return presence

    async def heartbeat(self, user_id: str) -> bool:
        """Process heartbeat from user."""
        if user_id not in self.presence_data:
            return False

        self.presence_data[user_id].last_heartbeat = datetime.now(UTC)
        return True

    async def set_document_focus(
        self,
        user_id: str,
        document_id: str,
        activity: ActivityType = ActivityType.VIEWING,
        cursor: CursorPosition | None = None,
    ) -> None:
        """Set user's current document focus."""
        if user_id not in self.presence_data:
            return

        presence = self.presence_data[user_id]

        # Remove from previous document
        if presence.current_document and presence.current_document != document_id:
            old_doc = presence.current_document
            if old_doc in self.document_viewers:
                self.document_viewers[old_doc].discard(user_id)
                await self._emit_event(
                    "user_left_document",
                    {
                        "user_id": user_id,
                        "document_id": old_doc,
                    },
                )

        # Add to new document
        presence.current_document = document_id
        presence.current_activity = activity
        presence.cursor_position = cursor
        presence.last_active = datetime.now(UTC)

        if document_id not in self.document_viewers:
            self.document_viewers[document_id] = set()
        self.document_viewers[document_id].add(user_id)

        await self._emit_event(
            "user_joined_document",
            {
                "user_id": user_id,
                "document_id": document_id,
                "activity": activity.value,
            },
        )

    async def update_cursor(
        self,
        user_id: str,
        cursor: CursorPosition,
    ) -> None:
        """Update user cursor position."""
        if user_id not in self.presence_data:
            return

        presence = self.presence_data[user_id]
        presence.cursor_position = cursor
        presence.last_active = datetime.now(UTC)

        if presence.current_document:
            await self._emit_event(
                "cursor_moved",
                {
                    "user_id": user_id,
                    "document_id": presence.current_document,
                    "cursor": cursor.model_dump(),
                },
            )

    def get_document_participants(self, document_id: str) -> list[UserPresence]:
        """Get all participants viewing a document."""
        user_ids = self.document_viewers.get(document_id, set())
        return [
            self.presence_data[uid]
            for uid in user_ids
            if uid in self.presence_data
            and self.presence_data[uid].is_active(self.heartbeat_timeout)
        ]

    async def cleanup_stale(self) -> list[str]:
        """Clean up stale presence data."""
        stale_users = []
        threshold = datetime.now(UTC) - timedelta(seconds=self.heartbeat_timeout)

        for user_id, presence in list(self.presence_data.items()):
            if presence.last_heartbeat < threshold:
                stale_users.append(user_id)
                presence.status = PresenceStatus.OFFLINE

                # Remove from documents
                if presence.current_document in self.document_viewers:
                    self.document_viewers[presence.current_document].discard(user_id)

                await self._emit_event("user_went_offline", {"user_id": user_id})

        return stale_users

    def on_event(self, handler: EventHandler) -> None:
        """Register event handler."""
        self.event_handlers.append(handler)

    async def _emit_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Emit event to handlers."""
        for handler in self.event_handlers:
            try:
                await handler(event_type, data)
            except Exception:
                pass  # Don't let handler errors break presence


# =============================================================================
# Operational Transform Engine
# =============================================================================


@dataclass
class OTEngine:
    """Operational Transformation engine for collaborative editing."""

    def transform(
        self,
        op1: Operation,
        op2: Operation,
    ) -> tuple[Operation, Operation]:
        """Transform two concurrent operations."""
        # Both are inserts
        if (
            op1.operation_type == OperationType.INSERT
            and op2.operation_type == OperationType.INSERT
        ):
            return self._transform_insert_insert(op1, op2)

        # Insert and delete
        if (
            op1.operation_type == OperationType.INSERT
            and op2.operation_type == OperationType.DELETE
        ):
            return self._transform_insert_delete(op1, op2)

        if (
            op1.operation_type == OperationType.DELETE
            and op2.operation_type == OperationType.INSERT
        ):
            op2_prime, op1_prime = self._transform_insert_delete(op2, op1)
            return op1_prime, op2_prime

        # Both are deletes
        if (
            op1.operation_type == OperationType.DELETE
            and op2.operation_type == OperationType.DELETE
        ):
            return self._transform_delete_delete(op1, op2)

        return op1, op2

    def _transform_insert_insert(
        self,
        op1: Operation,
        op2: Operation,
    ) -> tuple[Operation, Operation]:
        """Transform two insert operations."""
        op1_prime = op1.model_copy()
        op2_prime = op2.model_copy()

        if op1.position < op2.position:
            op2_prime.position += len(op1.content)
        elif op1.position > op2.position:
            op1_prime.position += len(op2.content)
        else:
            # Same position - use user_id for deterministic ordering
            if op1.user_id < op2.user_id:
                op2_prime.position += len(op1.content)
            else:
                op1_prime.position += len(op2.content)

        return op1_prime, op2_prime

    def _transform_insert_delete(
        self,
        insert_op: Operation,
        delete_op: Operation,
    ) -> tuple[Operation, Operation]:
        """Transform insert against delete."""
        insert_prime = insert_op.model_copy()
        delete_prime = delete_op.model_copy()

        if insert_op.position <= delete_op.position:
            delete_prime.position += len(insert_op.content)
        elif insert_op.position >= delete_op.position + delete_op.length:
            insert_prime.position -= delete_op.length
        else:
            # Insert is within deleted range
            insert_prime.position = delete_op.position

        return insert_prime, delete_prime

    def _transform_delete_delete(
        self,
        op1: Operation,
        op2: Operation,
    ) -> tuple[Operation, Operation]:
        """Transform two delete operations."""
        op1_prime = op1.model_copy()
        op2_prime = op2.model_copy()

        if op1.position >= op2.position + op2.length:
            op1_prime.position -= op2.length
        elif op2.position >= op1.position + op1.length:
            op2_prime.position -= op1.length
        elif (
            op1.position >= op2.position and op1.position + op1.length <= op2.position + op2.length
        ):
            # op1 is within op2
            op1_prime.length = 0
            op2_prime.length -= op1.length
        elif (
            op2.position >= op1.position and op2.position + op2.length <= op1.position + op1.length
        ):
            # op2 is within op1
            op2_prime.length = 0
            op1_prime.length -= op2.length
        else:
            # Partial overlap
            if op1.position < op2.position:
                overlap = op1.position + op1.length - op2.position
                op1_prime.length -= overlap
                op2_prime.length -= overlap
                op2_prime.position = op1.position + op1_prime.length
            else:
                overlap = op2.position + op2.length - op1.position
                op2_prime.length -= overlap
                op1_prime.length -= overlap
                op1_prime.position = op2.position + op2_prime.length

        return op1_prime, op2_prime


# =============================================================================
# Collaboration Session Manager
# =============================================================================


@dataclass
class SessionManager:
    """Manages collaborative sessions."""

    sessions: dict[str, CollaborativeSession] = field(default_factory=dict)
    document_states: dict[str, DocumentState] = field(default_factory=dict)
    pending_operations: dict[str, list[Operation]] = field(default_factory=dict)
    ot_engine: OTEngine = field(default_factory=OTEngine)
    conflict_resolution: ConflictResolution = ConflictResolution.LAST_WRITE_WINS
    event_handlers: list[EventHandler] = field(default_factory=list)

    async def create_session(
        self,
        document_id: str,
        document_type: DocumentType,
        initial_content: str = "",
    ) -> CollaborativeSession:
        """Create new collaborative session."""
        session = CollaborativeSession(
            document_id=document_id,
            document_type=document_type,
        )

        self.sessions[session.session_id] = session
        self.document_states[document_id] = DocumentState(
            document_id=document_id,
            content=initial_content,
        )
        self.pending_operations[session.session_id] = []

        return session

    async def join_session(
        self,
        session_id: str,
        user_id: str,
    ) -> CollaborativeSession | None:
        """Join an existing session."""
        if session_id not in self.sessions:
            return None

        session = self.sessions[session_id]
        if user_id not in session.participants:
            session.participants.append(user_id)

        await self._emit_event(
            "user_joined_session",
            {
                "session_id": session_id,
                "user_id": user_id,
            },
        )

        return session

    async def leave_session(
        self,
        session_id: str,
        user_id: str,
    ) -> None:
        """Leave a session."""
        if session_id not in self.sessions:
            return

        session = self.sessions[session_id]
        if user_id in session.participants:
            session.participants.remove(user_id)
        if user_id in session.active_editors:
            session.active_editors.remove(user_id)

        await self._emit_event(
            "user_left_session",
            {
                "session_id": session_id,
                "user_id": user_id,
            },
        )

    async def apply_operation(
        self,
        session_id: str,
        operation: Operation,
    ) -> tuple[bool, Operation | None]:
        """Apply an operation to the document."""
        if session_id not in self.sessions:
            return False, None

        session = self.sessions[session_id]
        document_id = session.document_id

        if document_id not in self.document_states:
            return False, None

        state = self.document_states[document_id]

        # Transform against pending operations if needed
        transformed_op = operation
        if operation.base_version < session.version:
            # Get operations since base version
            pending = self.pending_operations.get(session_id, [])
            for pending_op in pending:
                if pending_op.base_version >= operation.base_version:
                    transformed_op, _ = self.ot_engine.transform(transformed_op, pending_op)

        # Apply the operation
        new_content = self._apply_to_content(state.content, transformed_op)
        state.content = new_content
        state.version += 1
        state.last_modified_by = operation.user_id
        state.last_modified_at = datetime.now(UTC)

        session.version = state.version
        session.updated_at = datetime.now(UTC)

        # Track operation
        transformed_op.is_applied = True
        transformed_op.base_version = session.version
        self.pending_operations[session_id].append(transformed_op)

        # Keep only recent operations
        if len(self.pending_operations[session_id]) > 100:
            self.pending_operations[session_id] = self.pending_operations[session_id][-100:]

        await self._emit_event(
            "operation_applied",
            {
                "session_id": session_id,
                "document_id": document_id,
                "operation": transformed_op.model_dump(),
                "version": session.version,
            },
        )

        return True, transformed_op

    def _apply_to_content(self, content: str, operation: Operation) -> str:
        """Apply operation to content string."""
        if operation.operation_type == OperationType.INSERT:
            return content[: operation.position] + operation.content + content[operation.position :]

        elif operation.operation_type == OperationType.DELETE:
            return content[: operation.position] + content[operation.position + operation.length :]

        elif operation.operation_type == OperationType.UPDATE:
            return (
                content[: operation.position]
                + operation.content
                + content[operation.position + operation.length :]
            )

        return content

    def get_document_state(self, document_id: str) -> DocumentState | None:
        """Get current document state."""
        return self.document_states.get(document_id)

    async def lock_document(
        self,
        session_id: str,
        user_id: str,
    ) -> bool:
        """Lock document for exclusive editing."""
        if session_id not in self.sessions:
            return False

        session = self.sessions[session_id]
        if session.is_locked and session.lock_holder != user_id:
            return False

        session.is_locked = True
        session.lock_holder = user_id

        await self._emit_event(
            "document_locked",
            {
                "session_id": session_id,
                "user_id": user_id,
            },
        )

        return True

    async def unlock_document(
        self,
        session_id: str,
        user_id: str,
    ) -> bool:
        """Unlock document."""
        if session_id not in self.sessions:
            return False

        session = self.sessions[session_id]
        if session.lock_holder != user_id:
            return False

        session.is_locked = False
        session.lock_holder = ""

        await self._emit_event(
            "document_unlocked",
            {
                "session_id": session_id,
                "user_id": user_id,
            },
        )

        return True

    def on_event(self, handler: EventHandler) -> None:
        """Register event handler."""
        self.event_handlers.append(handler)

    async def _emit_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Emit event to handlers."""
        for handler in self.event_handlers:
            try:
                await handler(event_type, data)
            except Exception:
                pass


# =============================================================================
# Comment Manager
# =============================================================================


@dataclass
class CommentManager:
    """Manages document comments."""

    comments: dict[str, Comment] = field(default_factory=dict)
    document_comments: dict[str, list[str]] = field(default_factory=dict)  # doc_id -> comment_ids

    def add_comment(
        self,
        document_id: str,
        user_id: str,
        content: str,
        **kwargs: Any,
    ) -> Comment:
        """Add a comment."""
        comment = Comment(
            document_id=document_id,
            user_id=user_id,
            content=content,
            **kwargs,
        )

        self.comments[comment.comment_id] = comment

        if document_id not in self.document_comments:
            self.document_comments[document_id] = []
        self.document_comments[document_id].append(comment.comment_id)

        return comment

    def reply_to_comment(
        self,
        parent_comment_id: str,
        user_id: str,
        content: str,
    ) -> Comment | None:
        """Reply to an existing comment."""
        parent = self.comments.get(parent_comment_id)
        if not parent:
            return None

        return self.add_comment(
            document_id=parent.document_id,
            user_id=user_id,
            content=content,
            parent_id=parent_comment_id,
        )

    def add_reaction(
        self,
        comment_id: str,
        user_id: str,
        emoji: str,
    ) -> bool:
        """Add reaction to comment."""
        if comment_id not in self.comments:
            return False

        comment = self.comments[comment_id]
        if emoji not in comment.reactions:
            comment.reactions[emoji] = []

        if user_id not in comment.reactions[emoji]:
            comment.reactions[emoji].append(user_id)

        return True

    def resolve_comment(self, comment_id: str) -> bool:
        """Mark comment as resolved."""
        if comment_id not in self.comments:
            return False

        self.comments[comment_id].is_resolved = True
        return True

    def get_document_comments(
        self,
        document_id: str,
        include_resolved: bool = False,
    ) -> list[Comment]:
        """Get comments for a document."""
        comment_ids = self.document_comments.get(document_id, [])
        comments = [self.comments[cid] for cid in comment_ids if cid in self.comments]

        if not include_resolved:
            comments = [c for c in comments if not c.is_resolved]

        return sorted(comments, key=lambda c: c.created_at)


# =============================================================================
# Activity Feed
# =============================================================================


@dataclass
class ActivityFeed:
    """Manages activity feed."""

    items: list[ActivityFeedItem] = field(default_factory=list)
    max_items: int = 1000
    subscriptions: dict[str, set[str]] = field(default_factory=dict)  # user_id -> target_ids

    def record_activity(
        self,
        user_id: str,
        activity_type: str,
        target_type: str,
        target_id: str,
        **kwargs: Any,
    ) -> ActivityFeedItem:
        """Record an activity."""
        item = ActivityFeedItem(
            user_id=user_id,
            activity_type=activity_type,
            target_type=target_type,
            target_id=target_id,
            **kwargs,
        )

        self.items.append(item)

        # Trim old items
        if len(self.items) > self.max_items:
            self.items = self.items[-self.max_items :]

        return item

    def get_feed(
        self,
        user_id: str,
        limit: int = 50,
        since: datetime | None = None,
    ) -> list[ActivityFeedItem]:
        """Get activity feed for user."""
        # Get subscribed targets
        subscribed = self.subscriptions.get(user_id, set())

        # Filter items
        items = [i for i in self.items if i.target_id in subscribed or i.user_id == user_id]

        if since:
            items = [i for i in items if i.timestamp > since]

        # Sort by time descending
        items = sorted(items, key=lambda x: x.timestamp, reverse=True)

        return items[:limit]

    def subscribe(self, user_id: str, target_id: str) -> None:
        """Subscribe to activity on a target."""
        if user_id not in self.subscriptions:
            self.subscriptions[user_id] = set()
        self.subscriptions[user_id].add(target_id)

    def unsubscribe(self, user_id: str, target_id: str) -> None:
        """Unsubscribe from a target."""
        if user_id in self.subscriptions:
            self.subscriptions[user_id].discard(target_id)


# =============================================================================
# Collaboration Hub (Main Interface)
# =============================================================================


@dataclass
class CollaborationHub:
    """Main collaboration interface."""

    presence_manager: PresenceManager = field(default_factory=PresenceManager)
    session_manager: SessionManager = field(default_factory=SessionManager)
    comment_manager: CommentManager = field(default_factory=CommentManager)
    activity_feed: ActivityFeed = field(default_factory=ActivityFeed)

    async def start_collaboration(
        self,
        document_id: str,
        document_type: DocumentType,
        user_id: str,
        username: str,
        initial_content: str = "",
    ) -> dict[str, Any]:
        """Start or join a collaborative session."""
        # Update presence
        presence = await self.presence_manager.update_presence(
            user_id=user_id,
            username=username,
            status=PresenceStatus.ONLINE,
        )

        # Find or create session
        session = None
        for s in self.session_manager.sessions.values():
            if s.document_id == document_id:
                session = s
                break

        if not session:
            session = await self.session_manager.create_session(
                document_id=document_id,
                document_type=document_type,
                initial_content=initial_content,
            )

        # Join session
        await self.session_manager.join_session(session.session_id, user_id)

        # Set document focus
        await self.presence_manager.set_document_focus(
            user_id=user_id,
            document_id=document_id,
            activity=ActivityType.VIEWING,
        )

        # Record activity
        self.activity_feed.record_activity(
            user_id=user_id,
            activity_type="joined_document",
            target_type=document_type.value,
            target_id=document_id,
        )

        return {
            "session": session,
            "presence": presence,
            "document_state": self.session_manager.get_document_state(document_id),
            "participants": self.presence_manager.get_document_participants(document_id),
            "comments": self.comment_manager.get_document_comments(document_id),
        }


# =============================================================================
# Global Instances
# =============================================================================


collaboration_hub = CollaborationHub()


__all__ = [
    # Enums
    "PresenceStatus",
    "ActivityType",
    "DocumentType",
    "OperationType",
    "ConflictResolution",
    # Models
    "CursorPosition",
    "UserPresence",
    "CollaborativeSession",
    "Operation",
    "DocumentState",
    "Conflict",
    "Comment",
    "ActivityFeedItem",
    # Managers
    "PresenceManager",
    "OTEngine",
    "SessionManager",
    "CommentManager",
    "ActivityFeed",
    "CollaborationHub",
    # Global instances
    "collaboration_hub",
]
