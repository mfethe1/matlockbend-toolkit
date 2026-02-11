import importlib
import unittest
from unittest.mock import patch


class _StubRiskManager:
    def __init__(self):
        self.calls = []
        self.loaded_path = None
        self.saved_path = None
        self.positions = []

    def load_state(self, filepath):
        self.loaded_path = filepath

    def save_state(self, filepath):
        self.saved_path = filepath

    def can_open_position(self, risk_amount, symbol=None, as_of=None):
        self.calls.append({"risk_amount": risk_amount, "symbol": symbol, "as_of": as_of})
        if symbol == "AAPL":
            return False, "AAPL risk concentration would exceed limit"
        return True, "Position approved within risk limits"


class MainTradingProposalTests(unittest.TestCase):
    def test_main_module_imports_as_package(self):
        module = importlib.import_module("trading.main")
        self.assertTrue(hasattr(module, "TradingBot"))

    def test_trading_bot_loads_risk_state_from_module_directory(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        self.assertTrue(stub_risk_manager.loaded_path.endswith("trading/risk_state.json"))
        self.assertEqual(bot.state_file, stub_risk_manager.loaded_path)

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

    def test_rejects_trade_when_premium_to_risk_ratio_below_threshold(self):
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
            return_value={"contracts": 2, "risk_amount": 1000.0, "expected_premium": 200.0},
        ):
            proposal = bot.propose_trade(
                {
                    "ticker": "MSFT",
                    "sentiment": {"sentiment": "NEUTRAL"},
                    "confirmation_score": 81,
                }
            )

        self.assertIsNone(proposal)
        self.assertEqual(stub_risk_manager.calls, [])

    def test_includes_premium_to_risk_ratio_in_trade_proposal(self):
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
            return_value={"contracts": 2, "risk_amount": 1000.0, "expected_premium": 350.0},
        ):
            proposal = bot.propose_trade(
                {
                    "ticker": "MSFT",
                    "sentiment": {"sentiment": "NEUTRAL"},
                    "confirmation_score": 81,
                }
            )

        self.assertIsNotNone(proposal)
        self.assertAlmostEqual(proposal["premium_to_risk_ratio"], 0.35)

    def test_staged_proposals_respect_aggregate_risk_limit(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        ok, _ = bot._proposal_fits_portfolio(
            {"ticker": "MSFT", "risk_amount": 8000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[{"ticker": "NVDA", "risk_amount": 8000.0}],
        )

        self.assertFalse(ok)

    def test_staged_proposals_respect_symbol_risk_limit(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        ok, _ = bot._proposal_fits_portfolio(
            {"ticker": "TSLA", "risk_amount": 4000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[{"ticker": "TSLA", "risk_amount": 4000.0}],
        )

        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
