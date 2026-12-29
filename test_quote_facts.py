import unittest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch

import pandas as pd

import monitor


class QuoteTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 29, tzinfo=timezone.utc)
        self.cache = {}
        with patch.object(monitor, "fetch_fundamentals", return_value={
            "market_cap": 60, "shares_outstanding": 10, "pt_mean": 11
        }):
            self.assertEqual(self.facts()["source"], "yahoo_info")

    def facts(self, days=0, close=7):
        return monitor.quote_facts("DEMO", {"close": close}, self.cache, self.now + timedelta(days=days))

    @patch.object(monitor, "fetch_fundamentals", return_value={})
    @patch.object(monitor.yf, "Ticker")
    def test_shares_from_independent_endpoint(self, provider, _):
        provider.return_value.get_shares_full.return_value = pd.Series([12], index=[self.now])
        result = self.facts()
        self.assertEqual(result["source"], "shares_series")
        self.assertEqual(result["market_cap"], 84)

    @patch.object(monitor, "fetch_fundamentals", return_value={"fund_error": "HTTPError"})
    @patch.object(monitor.yf, "Ticker", side_effect=TimeoutError)
    def test_limited_snapshot_does_not_refresh_itself(self, *_):
        self.assertEqual(self.facts(1)["market_cap"], 70)
        self.assertEqual(self.facts(2)["source"], "shares_snapshot")
        self.assertEqual(self.facts(2)["observed"], self.now.isoformat())
        self.assertIn("fund_error", self.facts(8))
        self.assertIn("fund_error", self.facts(1, None))
        self.assertIn("fund_error", self.facts(1, float("nan")))


if __name__ == "__main__":
    unittest.main()
