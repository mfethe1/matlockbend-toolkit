import unittest
from unittest.mock import Mock, patch

from trading.massive_client import MassiveClient


class MassiveClientOptionTickerTests(unittest.TestCase):
    def setUp(self):
        self.client = MassiveClient(api_key="test_key")

    def test_build_option_ticker_uses_rounding_for_strike(self):
        # Protect against float truncation edge case (100.1 * 1000 => 100099.999...)
        ticker = self.client._build_option_ticker("SPY", 100.1, "2026-03-20", "call")
        self.assertEqual(ticker, "O:SPY20260320C00100100")

    def test_rejects_invalid_option_type(self):
        with self.assertRaisesRegex(ValueError, "Invalid option_type"):
            self.client._build_option_ticker("SPY", 100.0, "2026-03-20", "invalid")


class MassiveClientSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.client = MassiveClient(api_key="test_key")

    @patch("trading.massive_client.MassiveClient._get")
    def test_get_options_snapshot_calls_expected_url(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {"results": {"greeks": {"delta": 0.31}}}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        result = self.client.get_options_snapshot("SPY", 100.1, "2026-03-20", "call")

        self.assertEqual(result, {"greeks": {"delta": 0.31}})
        mock_get.assert_called_once_with(
            "https://api.massive.com/v3/snapshot/options/SPY/O:SPY20260320C00100100",
            params={"apiKey": "test_key"},
            timeout=10,
        )

    @patch("trading.massive_client.MassiveClient._get")
    def test_get_options_snapshot_returns_none_for_invalid_option_type(self, mock_get):
        result = self.client.get_options_snapshot("SPY", 100.0, "2026-03-20", "bad")

        self.assertIsNone(result)
        mock_get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
