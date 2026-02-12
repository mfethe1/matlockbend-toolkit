import unittest
from datetime import datetime

from trading.config import TradingConfig
from trading.risk_manager import Position, PositionStatus, RiskManager


class RiskManagerStateTests(unittest.TestCase):
    def test_rejects_non_positive_risk(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        can_open, reason = rm.can_open_position(0.0)

        self.assertFalse(can_open)
        self.assertIn("positive finite", reason)

    def test_rejects_position_below_minimum_risk(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        can_open, reason = rm.can_open_position(250.0)

        self.assertFalse(can_open)
        self.assertIn("below minimum", reason)

    def test_allows_position_at_minimum_risk(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        can_open, reason = rm.can_open_position(float(cfg.min_risk_per_position))

        self.assertTrue(can_open)
        self.assertIn("approved", reason)

    def test_rejects_duplicate_position_id(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        first = Position(
            symbol="AAPL",
            strategy="iron_condor",
            entry_time=datetime(2026, 2, 11, 9, 0, 0),
            risk_amount=1000.0,
            premium_collected=300.0,
            status=PositionStatus.OPEN,
            position_id="dup-1",
        )
        duplicate = Position(
            symbol="MSFT",
            strategy="credit_spread",
            entry_time=datetime(2026, 2, 11, 9, 5, 0),
            risk_amount=1000.0,
            premium_collected=280.0,
            status=PositionStatus.OPEN,
            position_id="dup-1",
        )

        self.assertTrue(rm.add_position(first))
        self.assertFalse(rm.add_position(duplicate))
        self.assertEqual(len(rm.positions), 1)

    def test_rejects_position_not_open_status(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        pending_position = Position(
            symbol="AAPL",
            strategy="iron_condor",
            entry_time=datetime(2026, 2, 11, 9, 0, 0),
            risk_amount=1000.0,
            premium_collected=300.0,
            status=PositionStatus.PENDING,
            position_id="pending-1",
        )

        self.assertFalse(rm.add_position(pending_position))
        self.assertEqual(len(rm.positions), 0)

    def test_rejects_negative_premium_collected(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        bad_premium_position = Position(
            symbol="MSFT",
            strategy="credit_spread",
            entry_time=datetime(2026, 2, 11, 9, 5, 0),
            risk_amount=1000.0,
            premium_collected=-1.0,
            status=PositionStatus.OPEN,
            position_id="premium-1",
        )

        self.assertFalse(rm.add_position(bad_premium_position))
        self.assertEqual(len(rm.positions), 0)

    def test_rejects_position_below_min_credit_to_risk_ratio(self):
        cfg = TradingConfig(min_credit_to_risk_ratio=0.30)
        rm = RiskManager(cfg)

        weak_credit_position = Position(
            symbol="NVDA",
            strategy="credit_spread",
            entry_time=datetime(2026, 2, 11, 10, 0, 0),
            risk_amount=1000.0,
            premium_collected=250.0,
            status=PositionStatus.OPEN,
            position_id="credit-ratio-1",
        )

        self.assertFalse(rm.add_position(weak_credit_position))
        self.assertEqual(len(rm.positions), 0)

    def test_accepts_position_at_min_credit_to_risk_ratio(self):
        cfg = TradingConfig(min_credit_to_risk_ratio=0.30)
        rm = RiskManager(cfg)

        threshold_credit_position = Position(
            symbol="NVDA",
            strategy="credit_spread",
            entry_time=datetime(2026, 2, 11, 10, 5, 0),
            risk_amount=1000.0,
            premium_collected=300.0,
            status=PositionStatus.OPEN,
            position_id="credit-ratio-2",
        )

        self.assertTrue(rm.add_position(threshold_credit_position))
        self.assertEqual(len(rm.positions), 1)

    def test_add_position_normalizes_symbol_and_strategy(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        position = Position(
            symbol="  nvda ",
            strategy="  CREDIT_SPREAD  ",
            entry_time=datetime(2026, 2, 11, 10, 10, 0),
            risk_amount=1000.0,
            premium_collected=300.0,
            status=PositionStatus.OPEN,
            position_id="normalized-1",
        )

        self.assertTrue(rm.add_position(position))
        self.assertEqual(rm.positions[0].symbol, "NVDA")
        self.assertEqual(rm.positions[0].strategy, "credit_spread")

    def test_load_state_resets_in_memory_positions(self):
        cfg = TradingConfig()

        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"

            # Build and save initial state with one position
            rm_writer = RiskManager(cfg)
            rm_writer.positions = [
                Position(
                    symbol="AAPL",
                    strategy="iron_condor",
                    entry_time=datetime(2026, 2, 11, 9, 0, 0),
                    risk_amount=1500.0,
                    premium_collected=450.0,
                    status=PositionStatus.OPEN,
                    position_id="pos-1",
                )
            ]
            rm_writer.save_state(str(state_path))

            # Simulate stale in-memory data before load
            rm_reader = RiskManager(cfg)
            rm_reader.positions = [
                Position(
                    symbol="TSLA",
                    strategy="bear_call_spread",
                    entry_time=datetime(2026, 2, 11, 8, 30, 0),
                    risk_amount=1200.0,
                    premium_collected=350.0,
                    status=PositionStatus.OPEN,
                    position_id="stale-pos",
                )
            ]

            rm_reader.load_state(str(state_path))

            self.assertEqual(len(rm_reader.positions), 1)
            self.assertEqual(rm_reader.positions[0].symbol, "AAPL")
            self.assertEqual(rm_reader.positions[0].position_id, "pos-1")

    def test_save_state_creates_missing_parent_directories(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            nested_state_path = Path(tmpdir) / "nested" / "risk" / "risk_state.json"

            rm.save_state(str(nested_state_path))

            self.assertTrue(nested_state_path.exists())

    def test_load_state_handles_corrupt_json_by_starting_fresh(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            state_path.write_text("{ not-valid-json", encoding="utf-8")

            rm.daily_pnl = -999.0
            rm.daily_reset_time = datetime(2026, 2, 11, 8, 0, 0)
            rm.positions = [
                Position(
                    symbol="TSLA",
                    strategy="iron_condor",
                    entry_time=datetime(2026, 2, 11, 9, 0, 0),
                    risk_amount=1200.0,
                    premium_collected=300.0,
                    status=PositionStatus.OPEN,
                    position_id="stale-1",
                )
            ]

            rm.load_state(str(state_path))

            self.assertEqual(rm.daily_pnl, 0.0)
            self.assertIsNone(rm.daily_reset_time)
            self.assertEqual(rm.positions, [])

    def test_load_state_skips_malformed_positions_and_restores_valid_entries(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            state_payload = {
                "daily_pnl": -100.0,
                "daily_reset_time": "2026-02-11T08:00:00",
                "positions": [
                    {
                        "symbol": "AAPL",
                        "strategy": "iron_condor",
                        "entry_time": "2026-02-11T09:00:00",
                        "risk_amount": 1000.0,
                        "premium_collected": 300.0,
                        "status": "open",
                        "position_id": "valid-1",
                    },
                    {
                        "symbol": "MSFT",
                        "strategy": "credit_spread",
                        "entry_time": "2026-02-11T09:10:00",
                        "risk_amount": -500.0,
                        "premium_collected": 200.0,
                        "status": "open",
                        "position_id": "bad-risk",
                    },
                ],
            }
            state_path.write_text(json.dumps(state_payload), encoding="utf-8")

            rm.load_state(str(state_path))

            self.assertEqual(rm.daily_pnl, -100.0)
            self.assertEqual(len(rm.positions), 1)
            self.assertEqual(rm.positions[0].position_id, "valid-1")

    def test_load_state_non_finite_daily_pnl_starts_fresh(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            state_path.write_text(
                '{"daily_pnl": NaN, "daily_reset_time": "2026-02-11T08:00:00", "positions": []}',
                encoding="utf-8",
            )

            rm.load_state(str(state_path))

            self.assertEqual(rm.daily_pnl, 0.0)
            self.assertIsNone(rm.daily_reset_time)
            self.assertEqual(rm.positions, [])

    def test_load_state_skips_duplicate_position_ids(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            state_payload = {
                "daily_pnl": 0.0,
                "daily_reset_time": "2026-02-11T08:00:00",
                "positions": [
                    {
                        "symbol": "AAPL",
                        "strategy": "iron_condor",
                        "entry_time": "2026-02-11T09:00:00",
                        "risk_amount": 1000.0,
                        "premium_collected": 300.0,
                        "status": "open",
                        "position_id": "dup-1",
                    },
                    {
                        "symbol": "MSFT",
                        "strategy": "credit_spread",
                        "entry_time": "2026-02-11T09:10:00",
                        "risk_amount": 900.0,
                        "premium_collected": 250.0,
                        "status": "open",
                        "position_id": "dup-1",
                    },
                ],
            }
            state_path.write_text(json.dumps(state_payload), encoding="utf-8")

            rm.load_state(str(state_path))

            self.assertEqual(len(rm.positions), 1)
            self.assertEqual(rm.positions[0].position_id, "dup-1")
            self.assertEqual(rm.positions[0].symbol, "AAPL")

    def test_load_state_normalizes_symbol_and_strategy_values(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            state_payload = {
                "daily_pnl": 0.0,
                "daily_reset_time": "2026-02-11T08:00:00",
                "positions": [
                    {
                        "symbol": "  nvda  ",
                        "strategy": "  CREDIT_SPREAD  ",
                        "entry_time": "2026-02-11T09:00:00",
                        "risk_amount": 1000.0,
                        "premium_collected": 300.0,
                        "status": "open",
                        "position_id": "normalize-1",
                    }
                ],
            }
            state_path.write_text(json.dumps(state_payload), encoding="utf-8")

            rm.load_state(str(state_path))

            self.assertEqual(len(rm.positions), 1)
            self.assertEqual(rm.positions[0].symbol, "NVDA")
            self.assertEqual(rm.positions[0].strategy, "credit_spread")

    def test_save_state_rejects_non_finite_daily_pnl(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "risk_state.json"
            rm.daily_pnl = float("nan")

            with self.assertRaises(ValueError):
                rm.save_state(str(state_path))

            self.assertFalse(state_path.exists())

    def test_auto_resets_daily_pnl_on_new_day(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = -2500.0
        rm.daily_reset_time = datetime(2026, 2, 10, 16, 0, 0)

        can_open, reason = rm.can_open_position(
            float(cfg.min_risk_per_position),
            as_of=datetime(2026, 2, 11, 9, 30, 0),
        )

        self.assertTrue(can_open)
        self.assertIn("approved", reason)
        self.assertEqual(rm.daily_pnl, 0.0)
        self.assertEqual(rm.daily_reset_time.date(), datetime(2026, 2, 11).date())

    def test_does_not_reset_daily_pnl_same_day(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = -2500.0
        rm.daily_reset_time = datetime(2026, 2, 11, 8, 0, 0)

        can_open, reason = rm.can_open_position(
            float(cfg.min_risk_per_position),
            as_of=datetime(2026, 2, 11, 12, 0, 0),
        )

        self.assertFalse(can_open)
        self.assertIn("kill-switch triggered", reason)

    def test_close_position_rolls_daily_window_before_applying_pnl(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = -1500.0
        rm.daily_reset_time = datetime(2026, 2, 10, 16, 0, 0)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 10, 15, 45, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="pos-close-1",
            )
        ]

        closed = rm.close_position(
            "pos-close-1",
            pnl=300.0,
            as_of=datetime(2026, 2, 11, 9, 30, 0),
        )

        self.assertTrue(closed)
        self.assertEqual(rm.daily_pnl, 300.0)
        self.assertEqual(rm.daily_reset_time.date(), datetime(2026, 2, 11).date())

    def test_close_position_same_day_keeps_existing_daily_pnl(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = -500.0
        rm.daily_reset_time = datetime(2026, 2, 11, 8, 0, 0)
        rm.positions = [
            Position(
                symbol="MSFT",
                strategy="credit_spread",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=220.0,
                status=PositionStatus.OPEN,
                position_id="pos-close-2",
            )
        ]

        closed = rm.close_position(
            "pos-close-2",
            pnl=200.0,
            as_of=datetime(2026, 2, 11, 11, 0, 0),
        )

        self.assertTrue(closed)
        self.assertEqual(rm.daily_pnl, -300.0)

    def test_close_position_rejects_non_finite_pnl(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = 100.0
        rm.daily_reset_time = datetime(2026, 2, 11, 8, 0, 0)
        rm.positions = [
            Position(
                symbol="NVDA",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 15, 0),
                risk_amount=1000.0,
                premium_collected=280.0,
                status=PositionStatus.OPEN,
                position_id="pos-close-3",
            )
        ]

        closed = rm.close_position(
            "pos-close-3",
            pnl=float("nan"),
            as_of=datetime(2026, 2, 11, 11, 15, 0),
        )

        self.assertFalse(closed)
        self.assertEqual(rm.daily_pnl, 100.0)
        self.assertEqual(rm.positions[0].status, PositionStatus.OPEN)

    def test_status_reports_remaining_risk_and_slot_capacity(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = -250.0
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1200.0,
                premium_collected=320.0,
                status=PositionStatus.OPEN,
                position_id="status-1",
            ),
            Position(
                symbol="MSFT",
                strategy="credit_spread",
                entry_time=datetime(2026, 2, 11, 9, 10, 0),
                risk_amount=800.0,
                premium_collected=210.0,
                status=PositionStatus.OPEN,
                position_id="status-2",
            ),
        ]

        status = rm.get_status()

        self.assertEqual(status["open_positions"], 2)
        self.assertEqual(status["aggregate_risk"], 2000.0)
        self.assertEqual(status["position_slots_remaining"], cfg.max_concurrent_positions - 2)
        self.assertEqual(status["aggregate_risk_remaining"], cfg.aggregate_open_risk - 2000.0)
        self.assertEqual(status["daily_drawdown_remaining"], 1750.0)
        self.assertEqual(status["aggregate_risk_utilization_pct"], 13.33)
        self.assertEqual(status["daily_drawdown_utilization_pct"], 12.5)
        self.assertFalse(status["kill_switch_active"])

    def test_status_drawdown_remaining_clamps_to_zero_when_kill_switch_breached(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)

        rm.daily_pnl = cfg.daily_kill_switch - 100.0

        status = rm.get_status()

        self.assertTrue(status["kill_switch_active"])
        self.assertEqual(status["daily_drawdown_remaining"], 0.0)
        self.assertEqual(status["daily_drawdown_utilization_pct"], 105.0)

    def test_rejects_symbol_concentration_when_cap_exceeded(self):
        cfg = TradingConfig(max_risk_per_symbol=1500)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="conc-1",
            )
        ]

        can_open, reason = rm.can_open_position(600.0, symbol="aapl")

        self.assertFalse(can_open)
        self.assertIn("concentration", reason)

    def test_rejects_symbol_when_open_position_cap_reached(self):
        cfg = TradingConfig(max_open_positions_per_symbol=1, max_risk_per_symbol=10000)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="cap-1",
            )
        ]

        can_open, reason = rm.can_open_position(700.0, symbol="aapl")

        self.assertFalse(can_open)
        self.assertIn("open-position cap", reason)

    def test_rejects_symbol_cap_with_whitespace_variants(self):
        cfg = TradingConfig(max_open_positions_per_symbol=1, max_risk_per_symbol=10000)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="cap-ws-1",
            )
        ]

        can_open, reason = rm.can_open_position(700.0, symbol="  aapl  ")

        self.assertFalse(can_open)
        self.assertIn("open-position cap", reason)

    def test_rejects_strategy_when_open_position_cap_reached(self):
        cfg = TradingConfig(max_open_positions_per_strategy=1, max_risk_per_symbol=10000)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="strat-cap-1",
            )
        ]

        can_open, reason = rm.can_open_position(700.0, symbol="MSFT", strategy="IRON_CONDOR")

        self.assertFalse(can_open)
        self.assertIn("strategy cap", reason)

    def test_rejects_strategy_cap_with_whitespace_variants(self):
        cfg = TradingConfig(max_open_positions_per_strategy=1, max_risk_per_symbol=10000)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="strat-cap-ws-1",
            )
        ]

        can_open, reason = rm.can_open_position(
            700.0,
            symbol="MSFT",
            strategy="  IRON_CONDOR  ",
        )

        self.assertFalse(can_open)
        self.assertIn("strategy cap", reason)

    def test_rejects_strategy_when_risk_concentration_cap_exceeded(self):
        cfg = TradingConfig(max_risk_per_strategy=1500, max_risk_per_symbol=10000)
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1000.0,
                premium_collected=250.0,
                status=PositionStatus.OPEN,
                position_id="strat-risk-1",
            )
        ]

        can_open, reason = rm.can_open_position(600.0, symbol="MSFT", strategy="IRON_CONDOR")

        self.assertFalse(can_open)
        self.assertIn("strategy risk concentration", reason)

    def test_status_reports_per_symbol_risk_breakdown(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1200.0,
                premium_collected=300.0,
                status=PositionStatus.OPEN,
                position_id="sym-1",
            ),
            Position(
                symbol="aapl",
                strategy="credit_spread",
                entry_time=datetime(2026, 2, 11, 9, 15, 0),
                risk_amount=800.0,
                premium_collected=220.0,
                status=PositionStatus.OPEN,
                position_id="sym-2",
            ),
            Position(
                symbol="MSFT",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 20, 0),
                risk_amount=500.0,
                premium_collected=150.0,
                status=PositionStatus.OPEN,
                position_id="sym-3",
            ),
        ]

        status = rm.get_status()

        self.assertEqual(status["symbol_risk"]["AAPL"], 2000.0)
        self.assertEqual(status["symbol_risk"]["MSFT"], 500.0)
        self.assertEqual(status["symbol_risk_utilization_pct"]["AAPL"], 28.57)
        self.assertEqual(status["symbol_risk_utilization_pct"]["MSFT"], 7.14)
        self.assertEqual(status["symbol_position_counts"]["AAPL"], 2)
        self.assertEqual(status["symbol_position_counts"]["MSFT"], 1)
        self.assertEqual(status["symbol_position_utilization_pct"]["AAPL"], 100.0)
        self.assertEqual(status["symbol_position_utilization_pct"]["MSFT"], 50.0)
        self.assertEqual(status["max_risk_per_symbol"], cfg.max_risk_per_symbol)
        self.assertEqual(
            status["max_open_positions_per_symbol"], cfg.max_open_positions_per_symbol
        )
        self.assertEqual(
            status["max_open_positions_per_strategy"], cfg.max_open_positions_per_strategy
        )
        self.assertEqual(status["max_risk_per_strategy"], cfg.max_risk_per_strategy)
        self.assertEqual(status["strategy_position_counts"]["iron_condor"], 2)
        self.assertEqual(status["strategy_position_counts"]["credit_spread"], 1)
        self.assertEqual(status["strategy_position_utilization_pct"]["iron_condor"], 66.67)
        self.assertEqual(status["strategy_position_utilization_pct"]["credit_spread"], 33.33)
        self.assertEqual(status["strategy_risk"]["iron_condor"], 1700.0)
        self.assertEqual(status["strategy_risk"]["credit_spread"], 800.0)
        self.assertEqual(status["strategy_risk_utilization_pct"]["iron_condor"], 18.89)
        self.assertEqual(status["strategy_risk_utilization_pct"]["credit_spread"], 8.89)

    def test_status_includes_guardrail_alerts_when_limits_near_or_breached(self):
        cfg = TradingConfig(
            max_concurrent_positions=2,
            aggregate_open_risk=2000,
            max_risk_per_symbol=1000,
            max_open_positions_per_symbol=1,
            max_open_positions_per_strategy=1,
        )
        rm = RiskManager(cfg)
        rm.daily_pnl = cfg.daily_kill_switch
        rm.positions = [
            Position(
                symbol="AAPL",
                strategy="iron_condor",
                entry_time=datetime(2026, 2, 11, 9, 0, 0),
                risk_amount=1800.0,
                premium_collected=450.0,
                status=PositionStatus.OPEN,
                position_id="alert-1",
            )
        ]

        status = rm.get_status()

        self.assertTrue(status["guardrail_alerts"])
        self.assertTrue(any("KILL_SWITCH_ACTIVE" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("AGGREGATE_RISK_HIGH" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("DAILY_DRAWDOWN_HIGH" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("POSITION_CAP_NEAR" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("SYMBOL_CONCENTRATION_HIGH" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("SYMBOL_POSITION_CAP_HIGH" in alert for alert in status["guardrail_alerts"]))
        self.assertTrue(any("STRATEGY_CONCENTRATION_HIGH" in alert for alert in status["guardrail_alerts"]))

    def test_status_guardrail_alerts_empty_when_no_thresholds_hit(self):
        cfg = TradingConfig()
        rm = RiskManager(cfg)
        rm.daily_pnl = 100.0

        status = rm.get_status()

        self.assertEqual(status["guardrail_alerts"], [])


if __name__ == "__main__":
    unittest.main()
