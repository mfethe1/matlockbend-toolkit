import importlib
import unittest
from unittest.mock import patch


class _StubRiskManager:
    def __init__(self):
        self.calls = []

    def can_open_position(self, risk_amount, symbol=None, as_of=None):
        self.calls.append({"risk_amount": risk_amount, "symbol": symbol, "as_of": as_of})
        if symbol == "AAPL":
            return False, "AAPL risk concentration would exceed limit"
        return True, "Position approved within risk limits"


class MainTradingProposalTests(unittest.TestCase):
    def test_main_module_imports_as_package(self):
        module = importlib.import_module("trading.main")
        self.assertTrue(hasattr(module, "TradingBot"))

    def test_propose_trade_passes_symbol_to_risk_manager(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        with patch.object(bot, "select_strategy", return_value="iron_condor"), patch.object(
            bot,
            "calculate_position_sizing",
            return_value={"contracts": 2, "risk_amount": 1000.0, "expected_premium": 300.0},
        ):
            proposal = bot.propose_trade(
                {
                    "ticker": "AAPL",
                    "sentiment": {"sentiment": "NEUTRAL"},
                    "confirmation_score": 81,
                }
            )

        self.assertIsNone(proposal)
        self.assertEqual(stub_risk_manager.calls[0]["symbol"], "AAPL")


if __name__ == "__main__":
    unittest.main()
