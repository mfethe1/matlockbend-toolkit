"""
Load Testing for Webhook Processing

Simulates high-concurrency webhook scenarios:
- 1000+ concurrent ticket webhooks
- Burst traffic patterns
- Sustained high throughput
- Resource exhaustion scenarios

Run with: pytest tests/stress/test_load_webhooks.py -v --benchmark-enable
"""

import asyncio
import random
import time
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

# Optional benchmark support
try:
    import pytest_benchmark

    HAS_BENCHMARK = True
except ImportError:
    HAS_BENCHMARK = False


class MockDatabase:
    """Mock database for load testing."""

    def __init__(self):
        self.orgs = {}
        self.usage_records = []
        self.lock = asyncio.Lock()
        self.query_count = 0
        self.commit_count = 0

    async def execute(self, query):
        async with self.lock:
            self.query_count += 1
        await asyncio.sleep(0.001)  # Simulate DB latency
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = self.orgs.get("default")
        return mock_result

    async def commit(self):
        async with self.lock:
            self.commit_count += 1
        await asyncio.sleep(0.001)  # Simulate commit latency


class TestWebhookLoadBasic:
    """Basic load tests for webhook processing."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database."""
        from jiraflow.core.models import OrganizationModel

        db = MockDatabase()
        db.orgs["default"] = OrganizationModel(
            id=uuid4(),
            name="Load Test Org",
            slug="load-test",
            stripe_customer_id="cus_load",
        )
        return db

    @pytest.mark.asyncio
    async def test_100_concurrent_webhooks(self, mock_db):
        """Process 100 concurrent webhook requests."""
        from jiraflow.billing.webhooks import handle_subscription_created

        org_id = str(mock_db.orgs["default"].id)
        tasks = []

        for i in range(100):
            task = handle_subscription_created(
                session=mock_db,
                subscription_id=f"sub_{i}",
                organization_id=org_id,
                status="active",
                customer_id="cus_load",
            )
            tasks.append(task)

        start = time.time()
        await asyncio.gather(*tasks)
        duration = time.time() - start

        assert mock_db.commit_count >= 100
        assert duration < 5.0  # Should complete within 5 seconds

    @pytest.mark.asyncio
    async def test_500_concurrent_webhooks(self, mock_db):
        """Process 500 concurrent webhook requests."""
        from jiraflow.billing.webhooks import handle_subscription_updated

        tasks = []

        for i in range(500):
            task = handle_subscription_updated(
                session=mock_db,
                subscription_id=f"sub_{i % 100}",  # Reuse some subscription IDs
                status=random.choice(["active", "past_due", "trialing"]),
                cancel_at_period_end=random.choice([True, False]),
            )
            tasks.append(task)

        start = time.time()
        await asyncio.gather(*tasks)
        duration = time.time() - start

        assert duration < 10.0  # Should complete within 10 seconds

    @pytest.mark.asyncio
    async def test_1000_concurrent_webhooks(self, mock_db):
        """Process 1000 concurrent webhook requests."""
        from jiraflow.billing.webhooks import handle_invoice_paid

        tasks = []

        for i in range(1000):
            task = handle_invoice_paid(
                session=mock_db,
                invoice_id=f"in_{i}",
                subscription_id=f"sub_{i % 200}",
                amount_paid=random.randint(9900, 299900),
            )
            tasks.append(task)

        start = time.time()
        await asyncio.gather(*tasks)
        duration = time.time() - start

        # 1000 webhooks should complete in reasonable time
        assert duration < 15.0

    @pytest.mark.asyncio
    async def test_burst_traffic_pattern(self, mock_db):
        """Simulate burst traffic: quiet -> spike -> quiet."""
        from jiraflow.billing.webhooks import handle_subscription_created

        org_id = str(mock_db.orgs["default"].id)

        async def process_burst(count: int):
            tasks = [
                handle_subscription_created(
                    session=mock_db,
                    subscription_id=f"sub_burst_{i}",
                    organization_id=org_id,
                    status="active",
                    customer_id="cus_load",
                )
                for i in range(count)
            ]
            return await asyncio.gather(*tasks)

        # Phase 1: Light traffic
        start = time.time()
        await process_burst(10)
        phase1 = time.time() - start

        # Phase 2: Traffic spike
        start = time.time()
        await process_burst(500)
        phase2 = time.time() - start

        # Phase 3: Light traffic again
        start = time.time()
        await process_burst(10)
        phase3 = time.time() - start

        # Spike should be slower but still reasonable
        assert phase2 < 10.0
        # Recovery should be fast
        assert phase3 < 2.0


class TestWebhookMixedLoad:
    """Test mixed webhook types under load."""

    @pytest.fixture
    def mock_db(self):
        from jiraflow.core.models import OrganizationModel

        db = MockDatabase()
        db.orgs["default"] = OrganizationModel(
            id=uuid4(),
            name="Load Test Org",
            slug="load-test",
            stripe_customer_id="cus_load",
            stripe_subscription_id="sub_load",
        )
        return db

    @pytest.mark.asyncio
    async def test_mixed_webhook_types(self, mock_db):
        """Process mix of different webhook types concurrently."""
        from jiraflow.billing.webhooks import (
            handle_invoice_paid,
            handle_invoice_payment_failed,
            handle_subscription_created,
            handle_subscription_deleted,
            handle_subscription_updated,
        )

        org_id = str(mock_db.orgs["default"].id)
        tasks = []

        # Create mix of webhooks
        for i in range(200):
            webhook_type = i % 5

            if webhook_type == 0:
                task = handle_subscription_created(
                    session=mock_db,
                    subscription_id=f"sub_new_{i}",
                    organization_id=org_id,
                    status="active",
                    customer_id="cus_load",
                )
            elif webhook_type == 1:
                task = handle_subscription_updated(
                    session=mock_db,
                    subscription_id="sub_load",
                    status="active",
                    cancel_at_period_end=False,
                )
            elif webhook_type == 2:
                task = handle_invoice_paid(
                    session=mock_db,
                    invoice_id=f"in_{i}",
                    subscription_id="sub_load",
                    amount_paid=9900,
                )
            elif webhook_type == 3:
                task = handle_invoice_payment_failed(
                    session=mock_db,
                    invoice_id=f"in_fail_{i}",
                    subscription_id="sub_load",
                    attempt_count=1,
                )
            else:
                task = handle_subscription_deleted(
                    session=mock_db,
                    subscription_id=f"sub_del_{i}",
                )

            tasks.append(task)

        start = time.time()
        await asyncio.gather(*tasks, return_exceptions=True)
        duration = time.time() - start

        assert duration < 10.0


class TestUsageTrackingLoad:
    """Load tests for usage tracking."""

    @pytest.mark.asyncio
    async def test_1000_usage_records(self):
        """Record 1000 usage events concurrently."""
        from jiraflow.billing.models import UsageType
        from jiraflow.billing.service import BillingService

        service = BillingService()
        org_id = uuid4()
        sub_id = uuid4()

        async def record_usage(i: int):
            usage_type = [
                UsageType.TICKET_PROCESSED,
                UsageType.AGENT_MINUTES,
                UsageType.API_CALLS,
            ][i % 3]

            return await service.record_usage(
                organization_id=org_id,
                subscription_id=sub_id,
                usage_type=usage_type,
                quantity=random.randint(1, 100),
            )

        tasks = [record_usage(i) for i in range(1000)]

        start = time.time()
        results = await asyncio.gather(*tasks)
        duration = time.time() - start

        assert len(results) == 1000
        assert duration < 5.0

    @pytest.mark.asyncio
    @pytest.mark.skip(
        reason="Single async session doesn't support concurrent operations; requires session-per-request pattern"
    )
    async def test_usage_limit_check_load(self, db_session):
        from jiraflow.billing.models import PlanType, UsageType
        from jiraflow.billing.usage import UsageTracker

        tracker = UsageTracker(db=db_session)
        org_id = uuid4()

        async def check_limit(i: int):
            return await tracker.check_limit(
                organization_id=org_id,
                usage_type=UsageType.TICKET_PROCESSED,
                plan_type=PlanType.STARTER,
                requested_quantity=1,
            )

        tasks = [check_limit(i) for i in range(500)]

        start = time.time()
        results = await asyncio.gather(*tasks)
        duration = time.time() - start

        assert len(results) == 500
        assert all(r.allowed for r in results)
        assert duration < 3.0


class TestCircuitBreakerUnderLoad:
    """Test circuit breaker behavior under load."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_trips_under_failures(self):
        """Circuit breaker should trip after threshold failures."""
        from jiraflow.resilience.circuit_breaker import (
            CircuitBreaker,
            CircuitBreakerConfig,
            CircuitBreakerError,
            CircuitState,
        )

        config = CircuitBreakerConfig(
            failure_threshold=5,
            timeout=1.0,
            success_threshold=2,
        )
        breaker = CircuitBreaker("test_breaker", config)

        # Generate failures
        failures = 0
        for _ in range(10):
            try:

                async def failing_call():
                    raise Exception("Service unavailable")

                await breaker.execute(failing_call)
            except CircuitBreakerError:
                failures += 1
            except Exception:
                pass  # Expected failures

        # Circuit should be open after failures
        assert breaker.state in [CircuitState.OPEN, CircuitState.HALF_OPEN]

    @pytest.mark.asyncio
    async def test_circuit_breaker_recovery(self):
        """Circuit breaker should recover after timeout."""
        from jiraflow.resilience.circuit_breaker import (
            CircuitBreaker,
            CircuitBreakerConfig,
            CircuitState,
        )

        config = CircuitBreakerConfig(
            failure_threshold=2,
            timeout=0.1,  # Short timeout for test
            success_threshold=2,
        )
        breaker = CircuitBreaker("recovery_breaker", config)

        # Trip the circuit
        for _ in range(3):
            try:

                async def failing():
                    raise Exception("Fail")

                await breaker.execute(failing)
            except Exception:
                pass

        # Wait for timeout
        await asyncio.sleep(0.2)

        # Should be in half-open, try successful calls
        for _ in range(3):
            try:

                async def success():
                    return "ok"

                await breaker.execute(success)
            except Exception:
                pass

        # Should be closed after successes
        assert breaker.state == CircuitState.CLOSED


class TestStripeBillingServiceLoad:
    """Load tests for Stripe billing service."""

    @pytest.mark.asyncio
    async def test_concurrent_customer_creation(self):
        """Test concurrent customer creation with mocked Stripe."""
        from jiraflow.billing.service import BillingService
        from jiraflow.core.models import OrganizationModel

        async def create_customer(i: int):
            mock_session = AsyncMock()
            mock_org = OrganizationModel(
                id=uuid4(),
                name=f"Test Org {i}",
                slug=f"test-org-{i}",
            )
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = mock_org
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_session.commit = AsyncMock()

            service = BillingService(db=mock_session)

            with patch("stripe.Customer.create") as mock_create:
                mock_create.return_value = MagicMock(id=f"cus_{i}")
                return await service.create_customer(
                    organization_id=mock_org.id,
                    email=f"test{i}@example.com",
                    name=f"Test Org {i}",
                )

        tasks = [create_customer(i) for i in range(100)]

        start = time.time()
        results = await asyncio.gather(*tasks)
        duration = time.time() - start

        assert len(results) == 100
        assert all(r.id.startswith("cus_") for r in results)
        assert duration < 5.0

    @pytest.mark.asyncio
    async def test_concurrent_plan_lookups(self):
        """Test concurrent plan lookup performance."""
        from jiraflow.billing.models import PlanType
        from jiraflow.billing.service import BillingService

        service = BillingService()
        plan_types = list(PlanType)

        def lookup_plan(i: int):
            plan_type = plan_types[i % len(plan_types)]
            return service.get_plan(plan_type)

        start = time.time()
        results = [lookup_plan(i) for i in range(10000)]
        duration = time.time() - start

        assert len(results) == 10000
        assert duration < 1.0  # Should be very fast (in-memory)


# ============================================================================
# BENCHMARK TESTS (requires pytest-benchmark)
# ============================================================================

if HAS_BENCHMARK:

    class TestBenchmarks:
        """Benchmark tests for performance regression detection."""

        def test_plan_lookup_benchmark(self, benchmark):
            """Benchmark plan lookup performance."""
            from jiraflow.billing.models import PlanType
            from jiraflow.billing.service import BillingService

            service = BillingService()

            def lookup():
                for plan_type in PlanType:
                    service.get_plan(plan_type)

            benchmark(lookup)

        def test_usage_record_benchmark(self, benchmark):
            """Benchmark usage recording performance."""
            from jiraflow.billing.models import UsageType
            from jiraflow.billing.service import BillingService

            service = BillingService()
            org_id = uuid4()
            sub_id = uuid4()

            async def record():
                return await service.record_usage(
                    organization_id=org_id,
                    subscription_id=sub_id,
                    usage_type=UsageType.TICKET_PROCESSED,
                    quantity=1,
                )

            # Use asyncio.run() for each iteration to create a fresh event loop
            def sync_record():
                return asyncio.run(record())

            benchmark(sync_record)


# ============================================================================
# RESOURCE EXHAUSTION TESTS
# ============================================================================


class TestResourceExhaustion:
    """Test behavior under resource constraints."""

    @pytest.mark.asyncio
    async def test_memory_pressure_simulation(self):
        """Simulate memory pressure with large payloads."""
        from jiraflow.billing.service import BillingService

        service = BillingService()

        # Create large metadata payloads
        large_metadata = {"data": "x" * 10000}  # 10KB per record

        tasks = []
        for i in range(100):
            task = service.record_usage(
                organization_id=uuid4(),
                subscription_id=uuid4(),
                usage_type="ticket_processed",
                quantity=1,
                metadata=large_metadata,
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks)
        assert len(results) == 100

    @pytest.mark.asyncio
    async def test_connection_pool_exhaustion(self):
        """Simulate connection pool exhaustion scenario."""

        class SlowMockDatabase:
            """Mock database with configurable delay."""

            def __init__(self, delay: float = 0.1):
                self.delay = delay
                self.concurrent_connections = 0
                self.max_concurrent = 0
                self.lock = asyncio.Lock()

            async def execute(self, query):
                async with self.lock:
                    self.concurrent_connections += 1
                    self.max_concurrent = max(self.max_concurrent, self.concurrent_connections)

                await asyncio.sleep(self.delay)

                async with self.lock:
                    self.concurrent_connections -= 1

                mock_result = MagicMock()
                mock_result.scalar_one_or_none.return_value = None
                return mock_result

            async def commit(self):
                await asyncio.sleep(self.delay / 2)

        from jiraflow.billing.webhooks import handle_subscription_created

        db = SlowMockDatabase(delay=0.01)
        org_id = str(uuid4())

        tasks = [
            handle_subscription_created(
                session=db,
                subscription_id=f"sub_{i}",
                organization_id=org_id,
                status="active",
                customer_id="cus_test",
            )
            for i in range(50)
        ]

        await asyncio.gather(*tasks)

        # Check that connections were indeed concurrent
        assert db.max_concurrent > 1


# ============================================================================
# LATENCY TESTS
# ============================================================================


class TestLatencyRequirements:
    """Test latency requirements under various loads."""

    @pytest.mark.asyncio
    async def test_p99_latency_under_load(self):
        """Measure p99 latency under load."""
        from jiraflow.billing.service import BillingService

        service = BillingService()
        latencies = []

        async def timed_operation():
            start = time.time()
            await service.record_usage(
                organization_id=uuid4(),
                subscription_id=uuid4(),
                usage_type="ticket_processed",
                quantity=1,
            )
            return time.time() - start

        # Run operations concurrently
        tasks = [timed_operation() for _ in range(100)]
        latencies = await asyncio.gather(*tasks)

        # Sort and get p99
        sorted_latencies = sorted(latencies)
        p99_index = int(len(sorted_latencies) * 0.99)
        p99_latency = sorted_latencies[p99_index]

        # p99 should be under 100ms for this simple operation
        assert p99_latency < 0.1

    @pytest.mark.asyncio
    async def test_webhook_processing_latency(self):
        """Measure webhook processing latency."""
        from jiraflow.billing.webhooks import handle_invoice_paid

        mock_session = AsyncMock()
        from jiraflow.core.models import OrganizationModel

        mock_org = OrganizationModel(
            id=uuid4(),
            name="Test",
            slug="test",
            stripe_subscription_id="sub_test",
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_org
        mock_session.execute = AsyncMock(return_value=mock_result)
        mock_session.commit = AsyncMock()

        latencies = []

        for _ in range(50):
            start = time.time()
            await handle_invoice_paid(
                session=mock_session,
                invoice_id=f"in_{uuid4()}",
                subscription_id="sub_test",
                amount_paid=9900,
            )
            latencies.append(time.time() - start)

        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)

        # Average should be very fast
        assert avg_latency < 0.01
        # Max should still be reasonable
        assert max_latency < 0.1
