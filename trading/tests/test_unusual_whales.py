import unittest

from trading.unusual_whales import UnusualWhalesClient


class UnusualWhalesClientTests(unittest.TestCase):
    def test_analyze_flow_sentiment_handles_string_numbers(self):
        client = UnusualWhalesClient(api_key="test")

        client.get_options_flow = lambda ticker, limit=100: [
            {
                "option_type": "call",
                "sentiment": "bullish",
                "volume": "120",
                "premium": "75,000",
            },
            {
                "option_type": "put",
                "sentiment": "bearish",
                "volume": "80",
                "premium": "25000",
            },
            {
                "option_type": "call",
                "sentiment": "sell",
                "volume": "20",
                "premium": "5000",
            },
        ]

        result = client.analyze_flow_sentiment("AAPL")

        self.assertEqual(result["sentiment"], "BULLISH")
        self.assertAlmostEqual(result["bullish_volume"], 200.0)
        self.assertAlmostEqual(result["bearish_volume"], 20.0)
        self.assertAlmostEqual(result["net_premium"], 95000.0)
        self.assertEqual(result["total_trades"], 3)

    def test_scan_high_activity_uses_ticker_symbol_fallback(self):
        client = UnusualWhalesClient(api_key="test")

        client.get_whale_trades = lambda min_premium=50000: [
            {"ticker_symbol": "aapl"},
            {"ticker_symbol": "AAPL"},
            {"symbol": "MSFT"},
            {"ticker": "MSFT"},
            {"ticker": "msft"},
        ]

        result = client.scan_high_activity(min_trades=2)

        self.assertEqual(result[0], {"ticker": "MSFT", "trade_count": 3})
        self.assertEqual(result[1], {"ticker": "AAPL", "trade_count": 2})


if __name__ == "__main__":
    unittest.main()
