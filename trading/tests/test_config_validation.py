import os
import unittest
from unittest.mock import patch

from trading.config import TradingConfig


class TradingConfigValidationTests(unittest.TestCase):
    def test_rejects_non_positive_max_concurrent_positions(self):
        cfg = TradingConfig(max_concurrent_positions=0)
        with self.assertRaisesRegex(ValueError, "Max concurrent positions"):
            cfg.validate()

    def test_rejects_invalid_iv_rank_range(self):
        cfg = TradingConfig(min_iv_rank=120)
        with self.assertRaisesRegex(ValueError, "IV rank"):
            cfg.validate()

    def test_rejects_non_negative_daily_kill_switch(self):
        cfg = TradingConfig(daily_kill_switch=0)
        with self.assertRaisesRegex(ValueError, "kill-switch"):
            cfg.validate()

    def test_rejects_per_symbol_cap_below_per_position_max(self):
        cfg = TradingConfig(max_risk_per_position=3000, max_risk_per_symbol=2500)
        with self.assertRaisesRegex(ValueError, "Per-symbol"):
            cfg.validate()

    def test_rejects_per_symbol_cap_above_aggregate_risk(self):
        cfg = TradingConfig(aggregate_open_risk=10000, max_risk_per_symbol=12000)
        with self.assertRaisesRegex(ValueError, "aggregate"):
            cfg.validate()

    def test_rejects_invalid_min_credit_to_risk_ratio(self):
        cfg = TradingConfig(min_credit_to_risk_ratio=0)
        with self.assertRaisesRegex(ValueError, "credit/risk ratio"):
            cfg.validate()

    def test_rejects_non_positive_max_open_positions_per_symbol(self):
        cfg = TradingConfig(max_open_positions_per_symbol=0)
        with self.assertRaisesRegex(ValueError, "Max open positions per symbol"):
            cfg.validate()

    def test_rejects_invalid_min_confirmation_score(self):
        cfg = TradingConfig(min_confirmation_score=120)
        with self.assertRaisesRegex(ValueError, "confirmation score"):
            cfg.validate()

    def test_rejects_non_positive_max_open_positions_per_strategy(self):
        cfg = TradingConfig(max_open_positions_per_strategy=0)
        with self.assertRaisesRegex(ValueError, "Max open positions per strategy"):
            cfg.validate()

    def test_rejects_strategy_cap_above_max_concurrent_positions(self):
        cfg = TradingConfig(max_concurrent_positions=3, max_open_positions_per_strategy=4)
        with self.assertRaisesRegex(ValueError, "cannot exceed max concurrent"):
            cfg.validate()

    def test_rejects_symbol_cap_above_max_concurrent_positions(self):
        cfg = TradingConfig(max_concurrent_positions=2, max_open_positions_per_symbol=3)
        with self.assertRaisesRegex(ValueError, "cannot exceed max concurrent"):
            cfg.validate()

    def test_rejects_per_strategy_cap_below_per_position_max(self):
        cfg = TradingConfig(max_risk_per_position=3000, max_risk_per_strategy=2500)
        with self.assertRaisesRegex(ValueError, "Per-strategy"):
            cfg.validate()

    def test_rejects_per_strategy_cap_above_aggregate_risk(self):
        cfg = TradingConfig(aggregate_open_risk=10000, max_risk_per_strategy=12000)
        with self.assertRaisesRegex(ValueError, "aggregate"):
            cfg.validate()

    def test_reads_api_keys_from_environment(self):
        with patch.dict(
            os.environ,
            {
                "UNUSUAL_WHALES_API_KEY": "uw_test_key_123456789012345",
                "MASSIVE_API_KEY": "massive_test_key_123456789012345",
            },
            clear=False,
        ):
            cfg = TradingConfig()

        self.assertEqual(cfg.unusual_whales_api_key, "uw_test_key_123456789012345")
        self.assertEqual(cfg.massive_api_key, "massive_test_key_123456789012345")


if __name__ == "__main__":
    unittest.main()
