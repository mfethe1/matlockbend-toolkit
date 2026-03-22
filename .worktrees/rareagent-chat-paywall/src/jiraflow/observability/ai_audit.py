"""
AI Decision Audit Trail.

Provides comprehensive logging of all AI/LLM decisions for:
- Debugging agent behavior
- Compliance and accountability
- Performance analysis
- Cost tracking
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog

logger = structlog.get_logger()


class AuditEventType(str, Enum):
    """Types of auditable AI events."""

    LLM_CALL = "llm_call"
    TOOL_INVOCATION = "tool_invocation"
    FILE_READ = "file_read"
    FILE_WRITE = "file_write"
    FILE_DELETE = "file_delete"
    DECISION = "decision"
    ERROR = "error"
    COST = "cost"


@dataclass
class AuditEvent:
    """A single audit event."""

    id: str = field(default_factory=lambda: uuid4().hex)
    event_type: AuditEventType = AuditEventType.DECISION
    timestamp: datetime = field(default_factory=datetime.utcnow)

    # Context
    session_id: str = ""
    agent_id: str = ""
    ticket_id: str = ""
    organization_id: str = ""

    # Event details
    action: str = ""
    input_summary: str = ""
    output_summary: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    # For LLM calls
    model: str = ""
    prompt_hash: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: float = 0
    cost_usd: float = 0

    # For file operations
    file_path: str = ""
    lines_changed: int = 0
    diff_hash: str = ""

    # Status
    success: bool = True
    error_message: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "id": self.id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "session_id": self.session_id,
            "agent_id": self.agent_id,
            "ticket_id": self.ticket_id,
            "organization_id": self.organization_id,
            "action": self.action,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
            "metadata": self.metadata,
            "model": self.model,
            "prompt_hash": self.prompt_hash,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "latency_ms": self.latency_ms,
            "cost_usd": self.cost_usd,
            "file_path": self.file_path,
            "lines_changed": self.lines_changed,
            "diff_hash": self.diff_hash,
            "success": self.success,
            "error_message": self.error_message,
        }


class AuditStorage:
    """Base class for audit event storage."""

    async def store(self, event: AuditEvent) -> None:
        """Store an audit event."""
        raise NotImplementedError

    async def query(
        self,
        session_id: str | None = None,
        agent_id: str | None = None,
        event_type: AuditEventType | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """Query audit events."""
        raise NotImplementedError


class InMemoryAuditStorage(AuditStorage):
    """In-memory audit storage for development/testing."""

    def __init__(self, max_events: int = 10000):
        self._events: list[AuditEvent] = []
        self.max_events = max_events

    async def store(self, event: AuditEvent) -> None:
        """Store event in memory."""
        self._events.append(event)
        # Trim if exceeds max
        if len(self._events) > self.max_events:
            self._events = self._events[-self.max_events :]

    async def query(
        self,
        session_id: str | None = None,
        agent_id: str | None = None,
        event_type: AuditEventType | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """Query events from memory."""
        results = []

        for event in reversed(self._events):
            if session_id and event.session_id != session_id:
                continue
            if agent_id and event.agent_id != agent_id:
                continue
            if event_type and event.event_type != event_type:
                continue
            if start_time and event.timestamp < start_time:
                continue
            if end_time and event.timestamp > end_time:
                continue

            results.append(event)
            if len(results) >= limit:
                break

        return results


class PostgresAuditStorage(AuditStorage):
    """PostgreSQL audit storage for production."""

    def __init__(self, connection_string: str | None = None):
        import os

        self.connection_string = connection_string or os.getenv("DATABASE_URL")
        self._pool: Any = None

    async def _get_pool(self) -> Any:
        """Get database connection pool."""
        if self._pool is None:
            import asyncpg

            self._pool = await asyncpg.create_pool(self.connection_string)
        return self._pool

    async def initialize(self) -> None:
        """Create audit table if not exists."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS ai_audit_trail (
                    id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    session_id TEXT,
                    agent_id TEXT,
                    ticket_id TEXT,
                    organization_id TEXT,
                    action TEXT,
                    input_summary TEXT,
                    output_summary TEXT,
                    metadata JSONB DEFAULT '{}',
                    model TEXT,
                    prompt_hash TEXT,
                    tokens_in INTEGER DEFAULT 0,
                    tokens_out INTEGER DEFAULT 0,
                    latency_ms FLOAT DEFAULT 0,
                    cost_usd FLOAT DEFAULT 0,
                    file_path TEXT,
                    lines_changed INTEGER DEFAULT 0,
                    diff_hash TEXT,
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT
                )
            """)

            # Indexes for common queries
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_session
                ON ai_audit_trail (session_id, timestamp DESC)
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_agent
                ON ai_audit_trail (agent_id, timestamp DESC)
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_type
                ON ai_audit_trail (event_type, timestamp DESC)
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_audit_org
                ON ai_audit_trail (organization_id, timestamp DESC)
            """)

    async def store(self, event: AuditEvent) -> None:
        """Store event in PostgreSQL."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO ai_audit_trail (
                    id, event_type, timestamp, session_id, agent_id, ticket_id,
                    organization_id, action, input_summary, output_summary,
                    metadata, model, prompt_hash, tokens_in, tokens_out,
                    latency_ms, cost_usd, file_path, lines_changed, diff_hash,
                    success, error_message
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                    $11, $12, $13, $14, $15, $16, $17, $18, $19, $20,
                    $21, $22
                )
                """,
                event.id,
                event.event_type.value,
                event.timestamp,
                event.session_id,
                event.agent_id,
                event.ticket_id,
                event.organization_id,
                event.action,
                event.input_summary,
                event.output_summary,
                json.dumps(event.metadata),
                event.model,
                event.prompt_hash,
                event.tokens_in,
                event.tokens_out,
                event.latency_ms,
                event.cost_usd,
                event.file_path,
                event.lines_changed,
                event.diff_hash,
                event.success,
                event.error_message,
            )

    async def query(
        self,
        session_id: str | None = None,
        agent_id: str | None = None,
        event_type: AuditEventType | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """Query events from PostgreSQL."""
        pool = await self._get_pool()

        conditions = []
        params = []
        param_count = 0

        if session_id:
            param_count += 1
            conditions.append(f"session_id = ${param_count}")
            params.append(session_id)

        if agent_id:
            param_count += 1
            conditions.append(f"agent_id = ${param_count}")
            params.append(agent_id)

        if event_type:
            param_count += 1
            conditions.append(f"event_type = ${param_count}")
            params.append(event_type.value)

        if start_time:
            param_count += 1
            conditions.append(f"timestamp >= ${param_count}")
            params.append(start_time)

        if end_time:
            param_count += 1
            conditions.append(f"timestamp <= ${param_count}")
            params.append(end_time)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        param_count += 1
        params.append(limit)

        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"""
                SELECT * FROM ai_audit_trail
                {where_clause}
                ORDER BY timestamp DESC
                LIMIT ${param_count}
                """,
                *params,
            )

            return [
                AuditEvent(
                    id=row["id"],
                    event_type=AuditEventType(row["event_type"]),
                    timestamp=row["timestamp"],
                    session_id=row["session_id"] or "",
                    agent_id=row["agent_id"] or "",
                    ticket_id=row["ticket_id"] or "",
                    organization_id=row["organization_id"] or "",
                    action=row["action"] or "",
                    input_summary=row["input_summary"] or "",
                    output_summary=row["output_summary"] or "",
                    metadata=json.loads(row["metadata"]) if row["metadata"] else {},
                    model=row["model"] or "",
                    prompt_hash=row["prompt_hash"] or "",
                    tokens_in=row["tokens_in"] or 0,
                    tokens_out=row["tokens_out"] or 0,
                    latency_ms=row["latency_ms"] or 0,
                    cost_usd=row["cost_usd"] or 0,
                    file_path=row["file_path"] or "",
                    lines_changed=row["lines_changed"] or 0,
                    diff_hash=row["diff_hash"] or "",
                    success=row["success"],
                    error_message=row["error_message"] or "",
                )
                for row in rows
            ]


class AIAuditTrail:
    """
    Main interface for AI audit trail.

    Usage:
        audit = AIAuditTrail(session_id="sess_123")

        # Log LLM call
        await audit.log_llm_call(
            model="claude-3-sonnet",
            prompt="Analyze this ticket...",
            response="The ticket appears to be...",
            tokens_in=150,
            tokens_out=200,
        )

        # Log file modification
        await audit.log_file_modification(
            file_path="src/main.py",
            action="edit",
            lines_changed=5,
            diff="@@ -10,3 +10,5 @@...",
        )

        # Log decision
        await audit.log_decision(
            action="assign_priority",
            input_data={"ticket": "PROJ-123"},
            output_data={"priority": "high"},
            reasoning="Ticket mentions production outage",
        )
    """

    # Model pricing (USD per 1M tokens)
    MODEL_PRICING = {
        "claude-3-opus": {"input": 15.0, "output": 75.0},
        "claude-3-sonnet": {"input": 3.0, "output": 15.0},
        "claude-3-haiku": {"input": 0.25, "output": 1.25},
        "gpt-4-turbo": {"input": 10.0, "output": 30.0},
        "gpt-4o": {"input": 5.0, "output": 15.0},
        "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
    }

    def __init__(
        self,
        storage: AuditStorage | None = None,
        session_id: str = "",
        agent_id: str = "",
        organization_id: str = "",
    ):
        self.storage = storage or InMemoryAuditStorage()
        self.session_id = session_id
        self.agent_id = agent_id
        self.organization_id = organization_id
        self._total_cost = 0.0
        self._total_tokens_in = 0
        self._total_tokens_out = 0

    def _hash_content(self, content: str) -> str:
        """Create hash of content for deduplication/tracking."""
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def _calculate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        """Calculate cost for model usage."""
        # Normalize model name
        model_key = None
        for key in self.MODEL_PRICING:
            if key in model.lower():
                model_key = key
                break

        if not model_key:
            return 0.0

        pricing = self.MODEL_PRICING[model_key]
        cost = (tokens_in / 1_000_000) * pricing["input"]
        cost += (tokens_out / 1_000_000) * pricing["output"]
        return cost

    async def log_llm_call(
        self,
        model: str,
        prompt: str,
        response: str,
        tokens_in: int,
        tokens_out: int,
        latency_ms: float = 0,
        ticket_id: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        """
        Log an LLM API call.

        This is CRITICAL for debugging "why did the agent do X?"
        """
        cost = self._calculate_cost(model, tokens_in, tokens_out)
        self._total_cost += cost
        self._total_tokens_in += tokens_in
        self._total_tokens_out += tokens_out

        event = AuditEvent(
            event_type=AuditEventType.LLM_CALL,
            session_id=self.session_id,
            agent_id=self.agent_id,
            organization_id=self.organization_id,
            ticket_id=ticket_id,
            action="llm_call",
            input_summary=prompt[:500] + "..." if len(prompt) > 500 else prompt,
            output_summary=response[:500] + "..." if len(response) > 500 else response,
            model=model,
            prompt_hash=self._hash_content(prompt),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            cost_usd=cost,
            metadata=metadata or {},
        )

        await self.storage.store(event)

        logger.info(
            "ai_audit_llm_call",
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=round(cost, 6),
            latency_ms=latency_ms,
        )

        return event

    async def log_tool_invocation(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        result: Any,
        duration_ms: float = 0,
        success: bool = True,
        error: str | None = None,
        ticket_id: str = "",
    ) -> AuditEvent:
        """Log a tool/function invocation by the agent."""
        event = AuditEvent(
            event_type=AuditEventType.TOOL_INVOCATION,
            session_id=self.session_id,
            agent_id=self.agent_id,
            organization_id=self.organization_id,
            ticket_id=ticket_id,
            action=f"tool:{tool_name}",
            input_summary=json.dumps(arguments)[:500],
            output_summary=str(result)[:500] if success else "",
            latency_ms=duration_ms,
            success=success,
            error_message=error or "",
            metadata={"tool_name": tool_name, "arguments": arguments},
        )

        await self.storage.store(event)

        logger.info(
            "ai_audit_tool_invocation",
            tool_name=tool_name,
            success=success,
            duration_ms=duration_ms,
        )

        return event

    async def log_file_modification(
        self,
        file_path: str,
        action: str,  # "read", "write", "edit", "delete"
        lines_changed: int = 0,
        diff: str = "",
        ticket_id: str = "",
    ) -> AuditEvent:
        """
        Log file system modifications.

        CRITICAL for debugging "why did the agent delete file X?"
        """
        event_type_map = {
            "read": AuditEventType.FILE_READ,
            "write": AuditEventType.FILE_WRITE,
            "edit": AuditEventType.FILE_WRITE,
            "delete": AuditEventType.FILE_DELETE,
        }

        event = AuditEvent(
            event_type=event_type_map.get(action, AuditEventType.FILE_WRITE),
            session_id=self.session_id,
            agent_id=self.agent_id,
            organization_id=self.organization_id,
            ticket_id=ticket_id,
            action=f"file:{action}",
            file_path=file_path,
            lines_changed=lines_changed,
            diff_hash=self._hash_content(diff) if diff else "",
            metadata={"diff_preview": diff[:1000] if diff else ""},
        )

        await self.storage.store(event)

        logger.info(
            "ai_audit_file_modification",
            action=action,
            file_path=file_path,
            lines_changed=lines_changed,
        )

        return event

    async def log_decision(
        self,
        action: str,
        input_data: dict[str, Any],
        output_data: dict[str, Any],
        reasoning: str = "",
        confidence: float = 0.0,
        ticket_id: str = "",
    ) -> AuditEvent:
        """Log a decision made by the agent."""
        event = AuditEvent(
            event_type=AuditEventType.DECISION,
            session_id=self.session_id,
            agent_id=self.agent_id,
            organization_id=self.organization_id,
            ticket_id=ticket_id,
            action=action,
            input_summary=json.dumps(input_data)[:500],
            output_summary=json.dumps(output_data)[:500],
            metadata={
                "input": input_data,
                "output": output_data,
                "reasoning": reasoning,
                "confidence": confidence,
            },
        )

        await self.storage.store(event)

        logger.info(
            "ai_audit_decision",
            action=action,
            confidence=confidence,
        )

        return event

    async def log_error(
        self,
        action: str,
        error_message: str,
        error_type: str = "",
        ticket_id: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        """Log an error that occurred during agent execution."""
        event = AuditEvent(
            event_type=AuditEventType.ERROR,
            session_id=self.session_id,
            agent_id=self.agent_id,
            organization_id=self.organization_id,
            ticket_id=ticket_id,
            action=action,
            error_message=error_message,
            success=False,
            metadata={"error_type": error_type, **(metadata or {})},
        )

        await self.storage.store(event)

        logger.error(
            "ai_audit_error",
            action=action,
            error_type=error_type,
            error_message=error_message,
        )

        return event

    def get_session_summary(self) -> dict[str, Any]:
        """Get summary of current session costs and usage."""
        return {
            "session_id": self.session_id,
            "total_cost_usd": round(self._total_cost, 6),
            "total_tokens_in": self._total_tokens_in,
            "total_tokens_out": self._total_tokens_out,
        }

    async def get_session_events(self, limit: int = 100) -> list[AuditEvent]:
        """Get all events for current session."""
        return await self.storage.query(session_id=self.session_id, limit=limit)


# Global singleton for easy access
_audit_trail: AIAuditTrail | None = None


def get_audit_trail() -> AIAuditTrail:
    """Get the global audit trail instance."""
    global _audit_trail
    if _audit_trail is None:
        _audit_trail = AIAuditTrail()
    return _audit_trail


def set_audit_trail(audit: AIAuditTrail) -> None:
    """Set the global audit trail instance."""
    global _audit_trail
    _audit_trail = audit
