"""
Database Optimization Tools.

Provides tools for database performance optimization:
- Query analysis and optimization suggestions
- Index recommendations
- Schema analysis and normalization
- Connection pool management
- Query caching strategies
- Database health monitoring
"""

import hashlib
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any


class QueryType(Enum):
    """Types of SQL queries."""

    SELECT = "select"
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"
    CREATE = "create"
    ALTER = "alter"
    DROP = "drop"
    TRUNCATE = "truncate"
    OTHER = "other"


class IndexType(Enum):
    """Types of database indexes."""

    BTREE = "btree"
    HASH = "hash"
    GIN = "gin"
    GIST = "gist"
    BRIN = "brin"
    FULLTEXT = "fulltext"
    COMPOSITE = "composite"


class OptimizationLevel(Enum):
    """Optimization suggestion urgency levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class HealthStatus(Enum):
    """Database health status."""

    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class QueryPlan:
    """Execution plan for a query."""

    query_hash: str
    query: str
    plan_type: str
    estimated_cost: float
    estimated_rows: int
    actual_rows: int | None = None
    actual_time_ms: float | None = None
    sequential_scans: int = 0
    index_scans: int = 0
    nested_loops: int = 0
    hash_joins: int = 0
    merge_joins: int = 0
    sorts: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class QueryStats:
    """Statistics for a query."""

    query_hash: str
    query_pattern: str
    query_type: QueryType
    call_count: int = 0
    total_time_ms: float = 0.0
    min_time_ms: float = float("inf")
    max_time_ms: float = 0.0
    avg_time_ms: float = 0.0
    total_rows: int = 0
    avg_rows: float = 0.0
    first_seen: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)

    def record_execution(self, time_ms: float, rows: int) -> None:
        """Record a query execution."""
        self.call_count += 1
        self.total_time_ms += time_ms
        self.min_time_ms = min(self.min_time_ms, time_ms)
        self.max_time_ms = max(self.max_time_ms, time_ms)
        self.avg_time_ms = self.total_time_ms / self.call_count
        self.total_rows += rows
        self.avg_rows = self.total_rows / self.call_count
        self.last_seen = datetime.now()


@dataclass
class IndexRecommendation:
    """Recommendation for a database index."""

    table: str
    columns: list[str]
    index_type: IndexType
    level: OptimizationLevel
    reason: str
    estimated_improvement: float  # Percentage
    affected_queries: list[str] = field(default_factory=list)
    create_statement: str = ""


@dataclass
class TableStats:
    """Statistics for a database table."""

    table_name: str
    schema: str = "public"
    row_count: int = 0
    dead_tuples: int = 0
    table_size_bytes: int = 0
    index_size_bytes: int = 0
    total_size_bytes: int = 0
    sequential_scans: int = 0
    index_scans: int = 0
    inserts: int = 0
    updates: int = 0
    deletes: int = 0
    last_vacuum: datetime | None = None
    last_analyze: datetime | None = None
    last_autovacuum: datetime | None = None

    @property
    def bloat_ratio(self) -> float:
        """Calculate table bloat ratio."""
        if self.row_count == 0:
            return 0.0
        return self.dead_tuples / (self.row_count + self.dead_tuples)

    @property
    def index_usage_ratio(self) -> float:
        """Calculate index usage ratio."""
        total_scans = self.sequential_scans + self.index_scans
        if total_scans == 0:
            return 1.0
        return self.index_scans / total_scans


@dataclass
class ConnectionPoolStats:
    """Connection pool statistics."""

    pool_name: str
    min_connections: int
    max_connections: int
    active_connections: int
    idle_connections: int
    waiting_requests: int
    total_connections_created: int = 0
    total_connections_destroyed: int = 0
    avg_wait_time_ms: float = 0.0
    max_wait_time_ms: float = 0.0
    connection_errors: int = 0

    @property
    def utilization(self) -> float:
        """Calculate pool utilization."""
        if self.max_connections == 0:
            return 0.0
        return self.active_connections / self.max_connections


@dataclass
class OptimizationSuggestion:
    """A database optimization suggestion."""

    suggestion_id: str
    level: OptimizationLevel
    category: str
    title: str
    description: str
    impact: str
    recommendation: str
    sql_before: str | None = None
    sql_after: str | None = None
    estimated_improvement: float = 0.0
    affected_tables: list[str] = field(default_factory=list)


@dataclass
class DatabaseHealth:
    """Overall database health status."""

    status: HealthStatus
    score: float  # 0-100
    connection_health: HealthStatus
    query_performance: HealthStatus
    storage_health: HealthStatus
    replication_health: HealthStatus
    issues: list[str] = field(default_factory=list)
    recommendations: list[OptimizationSuggestion] = field(default_factory=list)
    checked_at: datetime = field(default_factory=datetime.now)


class QueryAnalyzer:
    """Analyzes SQL queries for optimization opportunities."""

    def __init__(self) -> None:
        self._query_stats: dict[str, QueryStats] = {}
        self._query_plans: dict[str, QueryPlan] = {}
        self._slow_query_threshold_ms: float = 1000.0

    def _hash_query(self, query: str) -> str:
        """Generate a hash for a query pattern."""
        normalized = self._normalize_query(query)
        return hashlib.md5(normalized.encode()).hexdigest()[:16]

    def _normalize_query(self, query: str) -> str:
        """Normalize a query for comparison."""
        # Remove extra whitespace
        normalized = " ".join(query.split())
        # Replace literal values with placeholders
        normalized = re.sub(r"'[^']*'", "'?'", normalized)
        normalized = re.sub(r"\b\d+\b", "?", normalized)
        return normalized.lower()

    def _detect_query_type(self, query: str) -> QueryType:
        """Detect the type of SQL query."""
        query_upper = query.strip().upper()
        if query_upper.startswith("SELECT"):
            return QueryType.SELECT
        elif query_upper.startswith("INSERT"):
            return QueryType.INSERT
        elif query_upper.startswith("UPDATE"):
            return QueryType.UPDATE
        elif query_upper.startswith("DELETE"):
            return QueryType.DELETE
        elif query_upper.startswith("CREATE"):
            return QueryType.CREATE
        elif query_upper.startswith("ALTER"):
            return QueryType.ALTER
        elif query_upper.startswith("DROP"):
            return QueryType.DROP
        elif query_upper.startswith("TRUNCATE"):
            return QueryType.TRUNCATE
        return QueryType.OTHER

    def record_query(
        self, query: str, execution_time_ms: float, rows_affected: int = 0
    ) -> QueryStats:
        """Record a query execution."""
        query_hash = self._hash_query(query)

        if query_hash not in self._query_stats:
            self._query_stats[query_hash] = QueryStats(
                query_hash=query_hash,
                query_pattern=self._normalize_query(query),
                query_type=self._detect_query_type(query),
            )

        stats = self._query_stats[query_hash]
        stats.record_execution(execution_time_ms, rows_affected)

        return stats

    def analyze_query(self, query: str) -> list[OptimizationSuggestion]:
        """Analyze a query and suggest optimizations."""
        suggestions: list[OptimizationSuggestion] = []
        query_upper = query.upper()

        # Check for SELECT *
        if "SELECT *" in query_upper:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"select_star_{self._hash_query(query)}",
                    level=OptimizationLevel.MEDIUM,
                    category="query_pattern",
                    title="Avoid SELECT *",
                    description="Using SELECT * retrieves all columns which may be unnecessary.",
                    impact="Increased I/O and memory usage",
                    recommendation="Specify only the columns you need",
                    sql_before=query,
                    sql_after="SELECT column1, column2, ... FROM ...",
                )
            )

        # Check for missing WHERE clause on UPDATE/DELETE
        if ("UPDATE " in query_upper or "DELETE " in query_upper) and "WHERE" not in query_upper:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"missing_where_{self._hash_query(query)}",
                    level=OptimizationLevel.CRITICAL,
                    category="safety",
                    title="Missing WHERE clause",
                    description="UPDATE or DELETE without WHERE affects all rows.",
                    impact="Potential data loss or corruption",
                    recommendation="Add a WHERE clause to limit affected rows",
                )
            )

        # Check for LIKE with leading wildcard
        if re.search(r"LIKE\s+'%", query_upper):
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"leading_wildcard_{self._hash_query(query)}",
                    level=OptimizationLevel.MEDIUM,
                    category="index_usage",
                    title="Leading wildcard in LIKE",
                    description="LIKE patterns starting with % cannot use indexes.",
                    impact="Full table scan required",
                    recommendation="Consider full-text search or restructure the query",
                )
            )

        # Check for OR conditions that might prevent index usage
        if " OR " in query_upper and "WHERE" in query_upper:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"or_condition_{self._hash_query(query)}",
                    level=OptimizationLevel.LOW,
                    category="index_usage",
                    title="OR conditions may prevent index usage",
                    description="OR conditions can sometimes prevent optimal index usage.",
                    impact="Potential performance degradation",
                    recommendation="Consider using UNION for separate indexed lookups",
                )
            )

        # Check for NOT IN with subquery
        if "NOT IN" in query_upper and "SELECT" in query_upper:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"not_in_subquery_{self._hash_query(query)}",
                    level=OptimizationLevel.MEDIUM,
                    category="query_pattern",
                    title="NOT IN with subquery",
                    description="NOT IN with subquery can have poor performance.",
                    impact="Full scan of subquery for each row",
                    recommendation="Use NOT EXISTS or LEFT JOIN WHERE ... IS NULL",
                )
            )

        # Check for functions on indexed columns
        function_patterns = [
            r"WHERE\s+\w+\s*\(\s*\w+",
            r"UPPER\s*\(",
            r"LOWER\s*\(",
            r"TRIM\s*\(",
            r"COALESCE\s*\(",
        ]
        for pattern in function_patterns:
            if re.search(pattern, query_upper):
                suggestions.append(
                    OptimizationSuggestion(
                        suggestion_id=f"function_on_column_{self._hash_query(query)}",
                        level=OptimizationLevel.MEDIUM,
                        category="index_usage",
                        title="Function applied to column",
                        description="Functions on columns prevent index usage.",
                        impact="Index cannot be used for filtering",
                        recommendation="Use functional indexes or restructure query",
                    )
                )
                break

        return suggestions

    def get_slow_queries(self, threshold_ms: float | None = None) -> list[QueryStats]:
        """Get queries that exceed the slow query threshold."""
        threshold = threshold_ms or self._slow_query_threshold_ms
        return [stats for stats in self._query_stats.values() if stats.avg_time_ms > threshold]

    def get_top_queries_by_time(self, limit: int = 10) -> list[QueryStats]:
        """Get top queries by total execution time."""
        sorted_queries = sorted(
            self._query_stats.values(), key=lambda x: x.total_time_ms, reverse=True
        )
        return sorted_queries[:limit]

    def get_top_queries_by_calls(self, limit: int = 10) -> list[QueryStats]:
        """Get top queries by call count."""
        sorted_queries = sorted(
            self._query_stats.values(), key=lambda x: x.call_count, reverse=True
        )
        return sorted_queries[:limit]


class IndexAdvisor:
    """Recommends indexes based on query patterns."""

    def __init__(self) -> None:
        self._table_columns: dict[str, set[str]] = defaultdict(set)
        self._existing_indexes: dict[str, list[tuple[str, ...]]] = defaultdict(list)
        self._column_usage: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))

    def register_table(self, table: str, columns: list[str]) -> None:
        """Register a table and its columns."""
        self._table_columns[table] = set(columns)

    def register_existing_index(self, table: str, columns: tuple[str, ...]) -> None:
        """Register an existing index."""
        self._existing_indexes[table].append(columns)

    def record_column_usage(self, table: str, column: str, usage_type: str = "filter") -> None:
        """Record column usage in queries."""
        key = f"{table}.{column}"
        self._column_usage[usage_type][key] += 1

    def analyze_query_for_indexes(self, query: str) -> list[IndexRecommendation]:
        """Analyze a query and recommend indexes."""
        recommendations: list[IndexRecommendation] = []

        # Extract table and column references
        # This is a simplified parser - in practice, use a proper SQL parser

        # Look for WHERE clause columns
        where_match = re.search(
            r"WHERE\s+(.+?)(?:ORDER BY|GROUP BY|HAVING|LIMIT|$)", query, re.IGNORECASE | re.DOTALL
        )

        if where_match:
            where_clause = where_match.group(1)

            # Extract column references
            column_refs = re.findall(
                r"(\w+)\.(\w+)\s*(?:=|<|>|LIKE|IN|IS)", where_clause, re.IGNORECASE
            )

            for table, column in column_refs:
                self.record_column_usage(table, column, "filter")

        # Look for JOIN conditions
        join_matches = re.findall(
            r"JOIN\s+(\w+)\s+(?:\w+\s+)?ON\s+(\w+)\.(\w+)\s*=\s*(\w+)\.(\w+)", query, re.IGNORECASE
        )

        for _join_table, t1, c1, t2, c2 in join_matches:
            self.record_column_usage(t1, c1, "join")
            self.record_column_usage(t2, c2, "join")

        # Look for ORDER BY columns
        order_match = re.search(r"ORDER BY\s+(.+?)(?:LIMIT|$)", query, re.IGNORECASE)

        if order_match:
            order_clause = order_match.group(1)
            order_cols = re.findall(r"(\w+)\.(\w+)", order_clause)
            for table, column in order_cols:
                self.record_column_usage(table, column, "order")

        return recommendations

    def get_index_recommendations(self, min_usage: int = 10) -> list[IndexRecommendation]:
        """Get index recommendations based on column usage."""
        recommendations: list[IndexRecommendation] = []

        # Combine filter and join usage
        combined_usage: dict[str, int] = defaultdict(int)
        for usage_type in ["filter", "join"]:
            for key, count in self._column_usage[usage_type].items():
                combined_usage[key] += count

        # Group by table
        table_columns: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for key, count in combined_usage.items():
            if count >= min_usage:
                table, column = key.split(".", 1)
                table_columns[table].append((column, count))

        # Generate recommendations
        for table, columns in table_columns.items():
            # Sort by usage count
            columns.sort(key=lambda x: x[1], reverse=True)

            # Check if index already exists
            existing = self._existing_indexes.get(table, [])
            column_names = [c[0] for c in columns]

            for idx_columns in existing:
                if set(idx_columns) == set(column_names):
                    continue  # Index already exists

            if len(columns) == 1:
                col_name, usage = columns[0]
                recommendations.append(
                    IndexRecommendation(
                        table=table,
                        columns=[col_name],
                        index_type=IndexType.BTREE,
                        level=OptimizationLevel.MEDIUM if usage < 100 else OptimizationLevel.HIGH,
                        reason=f"Column used in {usage} queries",
                        estimated_improvement=min(30.0, usage * 0.5),
                        create_statement=f"CREATE INDEX idx_{table}_{col_name} ON {table} ({col_name})",
                    )
                )
            elif len(columns) > 1:
                # Composite index recommendation
                top_columns = [c[0] for c in columns[:3]]  # Max 3 columns
                total_usage = sum(c[1] for c in columns[:3])
                recommendations.append(
                    IndexRecommendation(
                        table=table,
                        columns=top_columns,
                        index_type=IndexType.COMPOSITE,
                        level=OptimizationLevel.HIGH,
                        reason=f"Columns frequently used together ({total_usage} queries)",
                        estimated_improvement=min(50.0, total_usage * 0.3),
                        create_statement=f"CREATE INDEX idx_{table}_{'_'.join(top_columns)} ON {table} ({', '.join(top_columns)})",
                    )
                )

        return recommendations


class SchemaAnalyzer:
    """Analyzes database schema for optimization opportunities."""

    def __init__(self) -> None:
        self._tables: dict[str, dict[str, Any]] = {}
        self._foreign_keys: list[dict[str, str]] = []

    def register_table(
        self, name: str, columns: dict[str, str], primary_key: list[str] | None = None
    ) -> None:
        """Register a table schema."""
        self._tables[name] = {"columns": columns, "primary_key": primary_key or []}

    def register_foreign_key(
        self, from_table: str, from_column: str, to_table: str, to_column: str
    ) -> None:
        """Register a foreign key relationship."""
        self._foreign_keys.append(
            {
                "from_table": from_table,
                "from_column": from_column,
                "to_table": to_table,
                "to_column": to_column,
            }
        )

    def analyze_normalization(self) -> list[OptimizationSuggestion]:
        """Analyze schema for normalization issues."""
        suggestions: list[OptimizationSuggestion] = []

        for table_name, table_info in self._tables.items():
            columns = table_info["columns"]

            # Check for potential denormalization (repeated column name patterns)
            column_names = list(columns.keys())

            # Look for numbered columns (e.g., phone1, phone2, phone3)
            for col in column_names:
                if re.match(r".*\d+$", col):
                    base_name = re.sub(r"\d+$", "", col)
                    similar = [c for c in column_names if c.startswith(base_name)]
                    if len(similar) > 1:
                        suggestions.append(
                            OptimizationSuggestion(
                                suggestion_id=f"denorm_{table_name}_{base_name}",
                                level=OptimizationLevel.MEDIUM,
                                category="normalization",
                                title=f"Potential denormalization in {table_name}",
                                description=f"Columns {similar} suggest repeated data that could be normalized.",
                                impact="Data redundancy and maintenance overhead",
                                recommendation=f"Consider creating a separate table for {base_name} values",
                                affected_tables=[table_name],
                            )
                        )
                        break

            # Check for wide tables (too many columns)
            if len(columns) > 30:
                suggestions.append(
                    OptimizationSuggestion(
                        suggestion_id=f"wide_table_{table_name}",
                        level=OptimizationLevel.LOW,
                        category="schema_design",
                        title=f"Wide table: {table_name}",
                        description=f"Table has {len(columns)} columns which may indicate poor design.",
                        impact="Query performance and maintenance complexity",
                        recommendation="Consider splitting into multiple related tables",
                        affected_tables=[table_name],
                    )
                )

            # Check for missing primary key
            if not table_info["primary_key"]:
                suggestions.append(
                    OptimizationSuggestion(
                        suggestion_id=f"no_pk_{table_name}",
                        level=OptimizationLevel.HIGH,
                        category="schema_design",
                        title=f"Missing primary key: {table_name}",
                        description="Table does not have a primary key defined.",
                        impact="Poor query performance and data integrity issues",
                        recommendation="Add a primary key column",
                        affected_tables=[table_name],
                    )
                )

        return suggestions

    def analyze_data_types(self) -> list[OptimizationSuggestion]:
        """Analyze column data types for optimization."""
        suggestions: list[OptimizationSuggestion] = []

        for table_name, table_info in self._tables.items():
            for col_name, col_type in table_info["columns"].items():
                col_type_upper = col_type.upper()

                # Check for inefficient text types
                if col_type_upper == "TEXT" and "email" in col_name.lower():
                    suggestions.append(
                        OptimizationSuggestion(
                            suggestion_id=f"datatype_{table_name}_{col_name}",
                            level=OptimizationLevel.LOW,
                            category="data_type",
                            title=f"Consider VARCHAR for {table_name}.{col_name}",
                            description="TEXT type for email column could be VARCHAR(255).",
                            impact="Slightly better storage and indexing",
                            recommendation="Use VARCHAR(255) for email columns",
                            affected_tables=[table_name],
                        )
                    )

                # Check for CHAR vs VARCHAR
                if col_type_upper.startswith("CHAR("):
                    suggestions.append(
                        OptimizationSuggestion(
                            suggestion_id=f"char_type_{table_name}_{col_name}",
                            level=OptimizationLevel.LOW,
                            category="data_type",
                            title=f"Consider VARCHAR instead of CHAR for {table_name}.{col_name}",
                            description="CHAR pads with spaces, VARCHAR is more efficient for variable-length data.",
                            impact="Storage optimization",
                            recommendation="Use VARCHAR unless fixed-length is required",
                            affected_tables=[table_name],
                        )
                    )

        return suggestions


class ConnectionPoolManager:
    """Manages database connection pool optimization."""

    def __init__(self) -> None:
        self._pools: dict[str, ConnectionPoolStats] = {}
        self._history: dict[str, list[tuple[datetime, ConnectionPoolStats]]] = defaultdict(list)

    def register_pool(self, name: str, min_connections: int, max_connections: int) -> None:
        """Register a connection pool."""
        self._pools[name] = ConnectionPoolStats(
            pool_name=name,
            min_connections=min_connections,
            max_connections=max_connections,
            active_connections=0,
            idle_connections=min_connections,
            waiting_requests=0,
        )

    def update_stats(
        self, pool_name: str, active: int, idle: int, waiting: int, avg_wait_ms: float = 0.0
    ) -> None:
        """Update pool statistics."""
        if pool_name not in self._pools:
            return

        pool = self._pools[pool_name]
        pool.active_connections = active
        pool.idle_connections = idle
        pool.waiting_requests = waiting
        pool.avg_wait_time_ms = avg_wait_ms

        # Store history
        self._history[pool_name].append(
            (
                datetime.now(),
                ConnectionPoolStats(
                    pool_name=pool_name,
                    min_connections=pool.min_connections,
                    max_connections=pool.max_connections,
                    active_connections=active,
                    idle_connections=idle,
                    waiting_requests=waiting,
                    avg_wait_time_ms=avg_wait_ms,
                    max_wait_time_ms=pool.max_wait_time_ms,
                ),
            )
        )

        # Trim old history
        cutoff = datetime.now() - timedelta(hours=24)
        self._history[pool_name] = [
            (ts, stats) for ts, stats in self._history[pool_name] if ts > cutoff
        ]

    def analyze_pool(self, pool_name: str) -> list[OptimizationSuggestion]:
        """Analyze pool and suggest optimizations."""
        suggestions: list[OptimizationSuggestion] = []

        if pool_name not in self._pools:
            return suggestions

        pool = self._pools[pool_name]
        history = self._history.get(pool_name, [])

        # Check for pool exhaustion
        if pool.utilization > 0.9:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"pool_exhaustion_{pool_name}",
                    level=OptimizationLevel.HIGH,
                    category="connection_pool",
                    title=f"High pool utilization: {pool_name}",
                    description=f"Pool utilization is {pool.utilization:.1%}, near capacity.",
                    impact="Connection wait times and potential timeouts",
                    recommendation=f"Increase max_connections from {pool.max_connections}",
                    estimated_improvement=20.0,
                )
            )

        # Check for waiting requests
        if pool.waiting_requests > 0:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"pool_waiting_{pool_name}",
                    level=OptimizationLevel.HIGH,
                    category="connection_pool",
                    title=f"Requests waiting for connections: {pool_name}",
                    description=f"{pool.waiting_requests} requests waiting for connections.",
                    impact="Increased response times",
                    recommendation="Increase pool size or optimize query execution time",
                    estimated_improvement=25.0,
                )
            )

        # Check for high wait times
        if pool.avg_wait_time_ms > 100:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id=f"pool_wait_time_{pool_name}",
                    level=OptimizationLevel.MEDIUM,
                    category="connection_pool",
                    title=f"High connection wait time: {pool_name}",
                    description=f"Average wait time is {pool.avg_wait_time_ms:.1f}ms.",
                    impact="Degraded application performance",
                    recommendation="Increase pool size or reduce query execution time",
                    estimated_improvement=15.0,
                )
            )

        # Check for over-provisioned pool
        if history:
            max_utilization = max(stats.utilization for _, stats in history)
            if max_utilization < 0.3 and pool.max_connections > 10:
                suggestions.append(
                    OptimizationSuggestion(
                        suggestion_id=f"pool_oversized_{pool_name}",
                        level=OptimizationLevel.LOW,
                        category="connection_pool",
                        title=f"Over-provisioned pool: {pool_name}",
                        description=f"Max utilization was only {max_utilization:.1%} in last 24h.",
                        impact="Unnecessary resource usage",
                        recommendation=f"Consider reducing max_connections from {pool.max_connections}",
                        estimated_improvement=5.0,
                    )
                )

        return suggestions

    def get_pool_stats(self, pool_name: str) -> ConnectionPoolStats | None:
        """Get current pool statistics."""
        return self._pools.get(pool_name)


class QueryCacheManager:
    """Manages query result caching strategies."""

    def __init__(self, max_cache_size: int = 1000) -> None:
        self._cache: dict[str, dict[str, Any]] = {}
        self._access_counts: dict[str, int] = defaultdict(int)
        self._cache_hits: int = 0
        self._cache_misses: int = 0
        self._max_cache_size = max_cache_size

    def _generate_cache_key(self, query: str, params: tuple[Any, ...] | None = None) -> str:
        """Generate a cache key for a query."""
        key_data = query + str(params or ())
        return hashlib.md5(key_data.encode()).hexdigest()

    def get(self, query: str, params: tuple[Any, ...] | None = None) -> Any | None:
        """Get cached result for a query."""
        key = self._generate_cache_key(query, params)

        if key in self._cache:
            entry = self._cache[key]
            if datetime.now() < entry["expires_at"]:
                self._cache_hits += 1
                self._access_counts[key] += 1
                return entry["result"]
            else:
                del self._cache[key]

        self._cache_misses += 1
        return None

    def set(
        self, query: str, result: Any, ttl_seconds: int = 300, params: tuple[Any, ...] | None = None
    ) -> None:
        """Cache a query result."""
        key = self._generate_cache_key(query, params)

        # Evict if cache is full
        if len(self._cache) >= self._max_cache_size:
            self._evict_lru()

        self._cache[key] = {
            "result": result,
            "expires_at": datetime.now() + timedelta(seconds=ttl_seconds),
            "query": query,
            "cached_at": datetime.now(),
        }

    def _evict_lru(self) -> None:
        """Evict least recently used entries."""
        if not self._cache:
            return

        # Find least accessed key
        sorted_keys = sorted(self._cache.keys(), key=lambda k: self._access_counts[k])

        # Remove bottom 10%
        remove_count = max(1, len(sorted_keys) // 10)
        for key in sorted_keys[:remove_count]:
            del self._cache[key]
            del self._access_counts[key]

    def invalidate(self, pattern: str | None = None) -> int:
        """Invalidate cache entries matching pattern."""
        if pattern is None:
            count = len(self._cache)
            self._cache.clear()
            self._access_counts.clear()
            return count

        keys_to_remove = [
            key for key, entry in self._cache.items() if pattern.lower() in entry["query"].lower()
        ]

        for key in keys_to_remove:
            del self._cache[key]
            if key in self._access_counts:
                del self._access_counts[key]

        return len(keys_to_remove)

    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self._cache_hits + self._cache_misses
        if total == 0:
            return 0.0
        return self._cache_hits / total

    def get_cache_recommendations(self) -> list[OptimizationSuggestion]:
        """Get cache optimization recommendations."""
        suggestions: list[OptimizationSuggestion] = []

        if self.hit_rate < 0.5 and self._cache_hits + self._cache_misses > 100:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id="low_cache_hit_rate",
                    level=OptimizationLevel.MEDIUM,
                    category="caching",
                    title="Low cache hit rate",
                    description=f"Cache hit rate is only {self.hit_rate:.1%}.",
                    impact="Suboptimal query performance",
                    recommendation="Review cache TTLs and cached queries",
                    estimated_improvement=20.0,
                )
            )

        if len(self._cache) >= self._max_cache_size * 0.9:
            suggestions.append(
                OptimizationSuggestion(
                    suggestion_id="cache_near_capacity",
                    level=OptimizationLevel.LOW,
                    category="caching",
                    title="Cache near capacity",
                    description=f"Cache is {len(self._cache)}/{self._max_cache_size} entries.",
                    impact="Increased cache evictions",
                    recommendation="Consider increasing cache size or reducing TTLs",
                    estimated_improvement=10.0,
                )
            )

        return suggestions


class DatabaseHealthChecker:
    """Monitors and reports database health."""

    def __init__(self) -> None:
        self._table_stats: dict[str, TableStats] = {}
        self._last_check: datetime | None = None

    def update_table_stats(self, stats: TableStats) -> None:
        """Update statistics for a table."""
        self._table_stats[stats.table_name] = stats

    def check_health(self) -> DatabaseHealth:
        """Perform comprehensive health check."""
        issues: list[str] = []
        recommendations: list[OptimizationSuggestion] = []

        # Initialize health scores
        connection_score = 100.0
        query_score = 100.0
        storage_score = 100.0
        replication_score = 100.0

        # Check table health
        for table_name, stats in self._table_stats.items():
            # Check for bloat
            if stats.bloat_ratio > 0.2:
                issues.append(f"High bloat on {table_name}: {stats.bloat_ratio:.1%}")
                storage_score -= 10
                recommendations.append(
                    OptimizationSuggestion(
                        suggestion_id=f"bloat_{table_name}",
                        level=OptimizationLevel.MEDIUM,
                        category="maintenance",
                        title=f"Table bloat: {table_name}",
                        description=f"Table has {stats.bloat_ratio:.1%} dead tuples.",
                        impact="Increased storage and slower scans",
                        recommendation="Run VACUUM FULL or pg_repack",
                        affected_tables=[table_name],
                    )
                )

            # Check for low index usage
            if stats.index_usage_ratio < 0.5 and stats.sequential_scans > 100:
                issues.append(f"Low index usage on {table_name}: {stats.index_usage_ratio:.1%}")
                query_score -= 15
                recommendations.append(
                    OptimizationSuggestion(
                        suggestion_id=f"low_index_usage_{table_name}",
                        level=OptimizationLevel.HIGH,
                        category="performance",
                        title=f"Low index usage: {table_name}",
                        description=f"Only {stats.index_usage_ratio:.1%} of scans use indexes.",
                        impact="Slow queries and high I/O",
                        recommendation="Review queries and add appropriate indexes",
                        affected_tables=[table_name],
                    )
                )

            # Check for stale statistics
            if stats.last_analyze:
                days_since_analyze = (datetime.now() - stats.last_analyze).days
                if days_since_analyze > 7:
                    issues.append(
                        f"Stale statistics on {table_name}: {days_since_analyze} days old"
                    )
                    query_score -= 5
                    recommendations.append(
                        OptimizationSuggestion(
                            suggestion_id=f"stale_stats_{table_name}",
                            level=OptimizationLevel.LOW,
                            category="maintenance",
                            title=f"Stale statistics: {table_name}",
                            description=f"Statistics are {days_since_analyze} days old.",
                            impact="Suboptimal query plans",
                            recommendation="Run ANALYZE on the table",
                            affected_tables=[table_name],
                        )
                    )

        # Calculate overall health
        overall_score = (
            connection_score * 0.25
            + query_score * 0.35
            + storage_score * 0.25
            + replication_score * 0.15
        )

        if overall_score >= 90:
            status = HealthStatus.HEALTHY
        elif overall_score >= 70:
            status = HealthStatus.WARNING
        else:
            status = HealthStatus.CRITICAL

        self._last_check = datetime.now()

        return DatabaseHealth(
            status=status,
            score=overall_score,
            connection_health=self._score_to_status(connection_score),
            query_performance=self._score_to_status(query_score),
            storage_health=self._score_to_status(storage_score),
            replication_health=self._score_to_status(replication_score),
            issues=issues,
            recommendations=recommendations,
            checked_at=self._last_check,
        )

    def _score_to_status(self, score: float) -> HealthStatus:
        """Convert a score to health status."""
        if score >= 90:
            return HealthStatus.HEALTHY
        elif score >= 70:
            return HealthStatus.WARNING
        else:
            return HealthStatus.CRITICAL


class DatabaseOptimizer:
    """Main database optimization orchestrator."""

    def __init__(self) -> None:
        self.query_analyzer = QueryAnalyzer()
        self.index_advisor = IndexAdvisor()
        self.schema_analyzer = SchemaAnalyzer()
        self.pool_manager = ConnectionPoolManager()
        self.cache_manager = QueryCacheManager()
        self.health_checker = DatabaseHealthChecker()

    def analyze_query(
        self, query: str, execution_time_ms: float = 0.0, rows_affected: int = 0
    ) -> list[OptimizationSuggestion]:
        """Analyze a query and return optimization suggestions."""
        # Record the query
        if execution_time_ms > 0:
            self.query_analyzer.record_query(query, execution_time_ms, rows_affected)

        # Get query-specific suggestions
        suggestions = self.query_analyzer.analyze_query(query)

        # Analyze for index recommendations
        self.index_advisor.analyze_query_for_indexes(query)

        return suggestions

    def get_all_recommendations(self) -> list[OptimizationSuggestion]:
        """Get all optimization recommendations."""
        recommendations: list[OptimizationSuggestion] = []

        # Query-level recommendations from slow queries
        for slow_query in self.query_analyzer.get_slow_queries():
            recommendations.append(
                OptimizationSuggestion(
                    suggestion_id=f"slow_query_{slow_query.query_hash}",
                    level=OptimizationLevel.HIGH,
                    category="query_performance",
                    title="Slow query detected",
                    description=f"Query averaging {slow_query.avg_time_ms:.0f}ms over {slow_query.call_count} calls.",
                    impact=f"Total time: {slow_query.total_time_ms:.0f}ms",
                    recommendation="Review and optimize this query",
                    sql_before=slow_query.query_pattern,
                    estimated_improvement=30.0,
                )
            )

        # Index recommendations
        for idx_rec in self.index_advisor.get_index_recommendations():
            recommendations.append(
                OptimizationSuggestion(
                    suggestion_id=f"index_{idx_rec.table}_{'_'.join(idx_rec.columns)}",
                    level=idx_rec.level,
                    category="indexing",
                    title=f"Index recommendation for {idx_rec.table}",
                    description=idx_rec.reason,
                    impact="Improved query performance",
                    recommendation=idx_rec.create_statement,
                    estimated_improvement=idx_rec.estimated_improvement,
                    affected_tables=[idx_rec.table],
                )
            )

        # Schema recommendations
        recommendations.extend(self.schema_analyzer.analyze_normalization())
        recommendations.extend(self.schema_analyzer.analyze_data_types())

        # Pool recommendations
        for pool_name in self.pool_manager._pools:
            recommendations.extend(self.pool_manager.analyze_pool(pool_name))

        # Cache recommendations
        recommendations.extend(self.cache_manager.get_cache_recommendations())

        # Sort by severity
        severity_order = {
            OptimizationLevel.CRITICAL: 0,
            OptimizationLevel.HIGH: 1,
            OptimizationLevel.MEDIUM: 2,
            OptimizationLevel.LOW: 3,
            OptimizationLevel.INFO: 4,
        }
        recommendations.sort(key=lambda x: severity_order[x.level])

        return recommendations

    def get_health_report(self) -> DatabaseHealth:
        """Get comprehensive database health report."""
        return self.health_checker.check_health()


# Module-level instance
database_optimizer = DatabaseOptimizer()
