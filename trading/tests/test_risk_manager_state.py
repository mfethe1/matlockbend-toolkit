import unittest
from datetime import datetime

from trading.config import TradingConfig
from trading.risk_manager import Position, PositionStatus, RiskManager


class RiskManagerStateTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
