import importlib
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch


class _StubRiskManager:
    def __init__(self):
        self.calls = []
        self.loaded_path = None
        self.saved_path = None
        self.positions = []
        self.status = {
            "aggregate_risk_remaining": 15000.0,
            "symbol_risk": {},
            "strategy_risk": {},
        }

    def load_state(self, filepath):
        self.loaded_path = filepath

    def save_state(self, filepath):
        self.saved_path = filepath

    def can_open_position(self, risk_amount, symbol=None, strategy=None, as_of=None):
        self.calls.append(
            {
                "risk_amount": risk_amount,
                "symbol": symbol,
                "strategy": strategy,
                "as_of": as_of,
            }
        )
        if symbol == "AAPL":
            return False, "AAPL risk concentration would exceed limit"
        return True, "Position approved within risk limits"

    def get_status(self):
        return self.status


class _StubWhalesClient:
    def __init__(self, score=70):
        self.score = score

    def analyze_flow_sentiment(self, _ticker):
        return {"sentiment": "NEUTRAL"}

    def get_confirmation_score(self, _ticker):
        return self.score


class _StubMassiveClient:
    def __init__(self, stocks):
        self._stocks = stocks

    def find_high_iv_stocks(self, min_iv_rank):
        return [stock for stock in self._stocks if stock["iv_rank"] >= min_iv_rank]


class _QuoteMassiveClient:
    def __init__(self, quote):
        self._quote = quote

    def get_stock_quote(self, _ticker):
        return self._quote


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

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        self.assertTrue(stub_risk_manager.loaded_path.endswith("trading/risk_state.json"))
        self.assertEqual(bot.state_file, stub_risk_manager.loaded_path)

    def test_propose_trade_passes_symbol_and_strategy_to_risk_manager(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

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
        self.assertEqual(stub_risk_manager.calls[0]["strategy"], "iron_condor")

    def test_rejects_trade_when_premium_to_risk_ratio_below_threshold(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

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

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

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
        self.assertEqual(proposal["projected_risk"]["projected_open_positions"], 1)
        self.assertEqual(proposal["projected_risk"]["projected_aggregate_risk"], 1000.0)
        self.assertEqual(
            proposal["projected_risk"]["projected_aggregate_risk_utilization_pct"],
            6.67,
        )

    def test_staged_proposals_respect_aggregate_risk_limit(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        ok, _ = bot._proposal_fits_portfolio(
            {"ticker": "MSFT", "strategy": "iron_condor", "risk_amount": 8000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[{"ticker": "NVDA", "strategy": "iron_condor", "risk_amount": 8000.0}],
        )

        self.assertFalse(ok)

    def test_staged_proposals_respect_symbol_risk_limit(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        ok, _ = bot._proposal_fits_portfolio(
            {"ticker": "TSLA", "strategy": "iron_condor", "risk_amount": 4000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[{"ticker": "TSLA", "strategy": "credit_spread", "risk_amount": 4000.0}],
        )

        self.assertFalse(ok)

    def test_staged_proposals_respect_symbol_position_cap(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.max_open_positions_per_symbol = 2
        ok, reason = bot._proposal_fits_portfolio(
            {"ticker": "TSLA", "strategy": "iron_condor", "risk_amount": 1000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[
                {"ticker": "TSLA", "strategy": "credit_spread", "risk_amount": 1000.0},
                {"ticker": "TSLA", "strategy": "iron_condor", "risk_amount": 1000.0},
            ],
        )

        self.assertFalse(ok)
        self.assertIn("open-position cap", reason)

    def test_staged_proposals_respect_strategy_position_cap(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.max_open_positions_per_strategy = 2
        ok, reason = bot._proposal_fits_portfolio(
            {"ticker": "TSLA", "strategy": "iron_condor", "risk_amount": 1000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[
                {"ticker": "MSFT", "strategy": "iron_condor", "risk_amount": 1000.0},
                {"ticker": "NVDA", "strategy": "iron_condor", "risk_amount": 1000.0},
            ],
        )

        self.assertFalse(ok)
        self.assertIn("strategy cap", reason)

    def test_staged_proposals_respect_strategy_risk_cap(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.max_open_positions_per_strategy = 10
        bot.config.max_risk_per_strategy = 5000
        ok, reason = bot._proposal_fits_portfolio(
            {"ticker": "TSLA", "strategy": "iron_condor", "risk_amount": 2000.0},
            current_open_positions=0,
            current_aggregate_risk=0.0,
            staged_proposals=[
                {"ticker": "MSFT", "strategy": "iron_condor", "risk_amount": 2000.0},
                {"ticker": "NVDA", "strategy": "iron_condor", "risk_amount": 2000.0},
            ],
        )

        self.assertFalse(ok)
        self.assertIn("strategy risk", reason)

    def test_scan_for_opportunities_dedupes_duplicate_tickers(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [
            {"ticker": "AAPL", "iv_rank": 80, "last_price": 190.0},
            {"ticker": "aapl", "iv_rank": 85, "last_price": 191.0},
            {"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0},
        ]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient()
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        opportunities = bot.scan_for_opportunities()
        self.assertEqual(len(opportunities), 2)
        tickers = {opp["ticker"] for opp in opportunities}
        self.assertEqual(tickers, {"AAPL", "MSFT"})

    def test_dedupe_prefers_highest_iv_rank_per_ticker(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient"
        ), patch.object(main_module, "MassiveClient"):
            bot = main_module.TradingBot()

        deduped = bot._dedupe_high_iv_stocks(
            [
                {"ticker": "NVDA", "iv_rank": 71, "last_price": 900.0},
                {"ticker": "nvda", "iv_rank": 89, "last_price": 905.0},
            ]
        )

        self.assertEqual(len(deduped), 1)
        self.assertEqual(deduped[0]["iv_rank"], 89)

    def test_dedupe_handles_string_iv_rank_without_type_errors(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient"
        ), patch.object(main_module, "MassiveClient"):
            bot = main_module.TradingBot()

        deduped = bot._dedupe_high_iv_stocks(
            [
                {"ticker": "TSLA", "iv_rank": "82.5", "last_price": 250.0},
                {"ticker": "tsla", "iv_rank": 79, "last_price": 249.5},
            ]
        )

        self.assertEqual(len(deduped), 1)
        self.assertEqual(deduped[0]["ticker"], "TSLA")
        self.assertAlmostEqual(deduped[0]["iv_rank"], 82.5)

    def test_dedupe_ignores_non_finite_iv_rank_values(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient"
        ), patch.object(main_module, "MassiveClient"):
            bot = main_module.TradingBot()

        deduped = bot._dedupe_high_iv_stocks(
            [
                {"ticker": "NVDA", "iv_rank": "inf", "last_price": 900.0},
                {"ticker": "nvda", "iv_rank": 77.0, "last_price": 902.0},
            ]
        )

        self.assertEqual(len(deduped), 1)
        self.assertEqual(deduped[0]["ticker"], "NVDA")
        self.assertEqual(deduped[0]["iv_rank"], 77.0)

    def test_scan_for_opportunities_respects_configurable_confirmation_floor(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "AAPL", "iv_rank": 80, "last_price": 190.0}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=55)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        bot.config.min_confirmation_score = 60
        opportunities = bot.scan_for_opportunities()
        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_skips_low_liquidity_underlyings(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [
            {"ticker": "AAPL", "iv_rank": 80, "last_price": 190.0, "volume": 50},
            {"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": 5000},
        ]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        bot.config.min_option_volume = 100
        opportunities = bot.scan_for_opportunities()

        self.assertEqual(len(opportunities), 1)
        self.assertEqual(opportunities[0]["ticker"], "MSFT")

    def test_scan_for_opportunities_accepts_numeric_string_volume(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": "2500"}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        bot.config.min_option_volume = 100
        opportunities = bot.scan_for_opportunities()

        self.assertEqual(len(opportunities), 1)
        self.assertEqual(opportunities[0]["ticker"], "MSFT")

    def test_scan_for_opportunities_rejects_invalid_volume_payload(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": "N/A"}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        bot.config.min_option_volume = 100
        opportunities = bot.scan_for_opportunities()

        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_skips_missing_last_price(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "volume": 1000}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        opportunities = bot.scan_for_opportunities()

        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_skips_near_term_earnings(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        near_term_earnings = (main_module.datetime.now() + main_module.timedelta(days=2)).strftime("%Y-%m-%d")
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": 1000, "earnings_date": near_term_earnings}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()
            bot.config.min_days_before_earnings = 7
            opportunities = bot.scan_for_opportunities()

        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_rejects_earnings_on_minimum_buffer_day(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        threshold_earnings = (main_module.datetime.now() + main_module.timedelta(days=7)).strftime("%Y-%m-%d")
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": 1000, "earnings_date": threshold_earnings}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()
            bot.config.min_days_before_earnings = 7
            opportunities = bot.scan_for_opportunities()

        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_accepts_far_enough_earnings(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        far_earnings = (main_module.datetime.now() + main_module.timedelta(days=20)).strftime("%Y-%m-%d")
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": 1000, "earnings_date": far_earnings}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()
            bot.config.min_days_before_earnings = 7
            opportunities = bot.scan_for_opportunities()

        self.assertEqual(len(opportunities), 1)
        self.assertEqual(opportunities[0]["ticker"], "MSFT")

    def test_scan_for_opportunities_rejects_invalid_earnings_payload(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": 420.0, "volume": 1000, "earnings_date": "soon"}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        opportunities = bot.scan_for_opportunities()
        self.assertEqual(opportunities, [])

    def test_scan_for_opportunities_accepts_numeric_string_last_price(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": "420.5", "volume": 1000}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        opportunities = bot.scan_for_opportunities()

        self.assertEqual(len(opportunities), 1)
        self.assertAlmostEqual(opportunities[0]["last_price"], 420.5)

    def test_option_spread_ratio_uses_bid_ask_midpoint(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.2}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        spread_ratio = bot._option_spread_width_ratio({"bid": 1.0, "ask": 1.2})
        self.assertAlmostEqual(spread_ratio, 0.1818181818)

    def test_option_spread_ratio_supports_alt_bid_ask_keys(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bp": 1.0, "ap": 1.2}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        spread_ratio = bot._option_spread_width_ratio({"bp": 1.0, "ap": 1.2})
        self.assertAlmostEqual(spread_ratio, 0.1818181818)

    def test_option_spread_ratio_rejects_generic_price_keys(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"p": 1.0, "P": 1.2}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        spread_ratio = bot._option_spread_width_ratio({"p": 1.0, "P": 1.2})
        self.assertIsNone(spread_ratio)

    def test_option_spread_ratio_rejects_non_finite_quotes(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": "nan", "ask": 1.2}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        spread_ratio = bot._option_spread_width_ratio({"bid": "nan", "ask": 1.2})
        self.assertIsNone(spread_ratio)

    def test_scan_for_opportunities_rejects_non_finite_last_price(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stocks = [{"ticker": "MSFT", "iv_rank": 82, "last_price": "inf", "volume": 1000}]

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", return_value=_StubWhalesClient(score=75)
        ), patch.object(main_module, "MassiveClient", return_value=_StubMassiveClient(stocks)):
            bot = main_module.TradingBot()

        opportunities = bot.scan_for_opportunities()
        self.assertEqual(opportunities, [])

    def test_propose_trade_rejects_wide_option_spreads(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 2.0}}}

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.max_spread_width = 0.10

        with patch.object(bot, "select_strategy", return_value="bull_put_spread"), patch.object(
            bot,
            "calculate_position_sizing",
            return_value={"contracts": 2, "risk_amount": 1000.0, "expected_premium": 350.0},
        ):
            proposal = bot.propose_trade(
                {
                    "ticker": "MSFT",
                    "sentiment": {"sentiment": "BULLISH"},
                    "confirmation_score": 81,
                }
            )

        self.assertIsNone(proposal)
        self.assertEqual(stub_risk_manager.calls, [])

    def test_calculate_position_sizing_rejects_quote_without_price_fields(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopWhales:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopWhales
        ), patch.object(main_module, "MassiveClient", return_value=_QuoteMassiveClient({"day": {"v": 1000000}})):
            bot = main_module.TradingBot()

        sizing = bot.calculate_position_sizing("iron_condor", "MSFT")
        self.assertEqual(sizing, {"contracts": 0, "risk_amount": 0, "expected_premium": 0})

    def test_calculate_position_sizing_uses_last_trade_price_fallback(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopWhales:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopWhales
        ), patch.object(
            main_module,
            "MassiveClient",
            return_value=_QuoteMassiveClient({"lastTrade": {"p": 510.0}}),
        ):
            bot = main_module.TradingBot()

        sizing = bot.calculate_position_sizing("iron_condor", "NVDA")
        self.assertEqual(sizing["contracts"], 5)
        self.assertEqual(sizing["risk_amount"], 2500.0)

    def test_propose_trade_includes_projected_symbol_and_strategy_risk_utilization(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stub_risk_manager.status.update(
            {
                "aggregate_risk": 2000.0,
                "open_positions": 2,
                "symbol_risk": {"MSFT": 1500.0},
                "strategy_risk": {"iron_condor": 2500.0},
            }
        )

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

            def get_delta_for_strike_selection(self, *_args, **_kwargs):
                return {"greeks": {"last_quote": {"bid": 1.0, "ask": 1.05}}}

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
        projected = proposal["projected_risk"]
        self.assertEqual(projected["projected_open_positions"], 3)
        self.assertEqual(projected["projected_symbol_risk"], 2500.0)
        self.assertEqual(projected["projected_strategy_risk"], 3500.0)
        self.assertEqual(projected["projected_symbol_risk_utilization_pct"], 35.71)
        self.assertEqual(projected["projected_strategy_risk_utilization_pct"], 38.89)

    def test_calculate_position_sizing_respects_remaining_aggregate_risk_budget(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stub_risk_manager.status["aggregate_risk_remaining"] = 1000.0

        class _NoopWhales:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopWhales
        ), patch.object(
            main_module,
            "MassiveClient",
            return_value=_QuoteMassiveClient({"lastTrade": {"p": 150.0}}),
        ):
            bot = main_module.TradingBot()

        sizing = bot.calculate_position_sizing("iron_condor", "NVDA")
        self.assertEqual(sizing["contracts"], 2)
        self.assertEqual(sizing["risk_amount"], 1000.0)

    def test_calculate_position_sizing_returns_zero_when_budget_below_min_risk(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()
        stub_risk_manager.status["aggregate_risk_remaining"] = 400.0

        class _NoopWhales:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopWhales
        ), patch.object(
            main_module,
            "MassiveClient",
            return_value=_QuoteMassiveClient({"lastTrade": {"p": 150.0}}),
        ):
            bot = main_module.TradingBot()

        sizing = bot.calculate_position_sizing("iron_condor", "NVDA")
        self.assertEqual(sizing, {"contracts": 0, "risk_amount": 0, "expected_premium": 0})

    def test_earnings_window_accepts_python_date_payload(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.min_days_before_earnings = 7
        far_earnings = date.today() + timedelta(days=10)
        ok, reason = bot._passes_earnings_window_check({"earnings_date": far_earnings})

        self.assertTrue(ok)
        self.assertIn("passed", reason.lower())

    def test_earnings_window_rejects_near_term_unix_timestamp(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.min_days_before_earnings = 7
        near_earnings_dt = datetime.now() + timedelta(days=2)
        ok, reason = bot._passes_earnings_window_check({"earnings_date": near_earnings_dt.timestamp()})

        self.assertFalse(ok)
        self.assertIn("Earnings in", reason)

    def test_earnings_window_rejects_near_term_unix_milliseconds_timestamp(self):
        main_module = importlib.import_module("trading.main")
        stub_risk_manager = _StubRiskManager()

        class _NoopClient:
            def __init__(self, *_args, **_kwargs):
                pass

        with patch.object(main_module, "RiskManager", return_value=stub_risk_manager), patch.object(
            main_module, "UnusualWhalesClient", _NoopClient
        ), patch.object(main_module, "MassiveClient", _NoopClient):
            bot = main_module.TradingBot()

        bot.config.min_days_before_earnings = 7
        near_earnings_dt = datetime.now() + timedelta(days=2)
        earnings_ms = near_earnings_dt.timestamp() * 1000
        ok, reason = bot._passes_earnings_window_check({"earnings_date": earnings_ms})

        self.assertFalse(ok)
        self.assertIn("Earnings in", reason)


if __name__ == "__main__":
    unittest.main()
