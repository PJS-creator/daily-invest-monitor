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

    @patch.object(monitor, "parse_globenewswire_page", side_effect=RuntimeError("403"))
    @patch.object(monitor.yf, "Ticker")
    def test_press_new_source_skips_old_articles(self, provider, _):
        provider.return_value.get_news.return_value = [
            {"content": {"title": day, "pubDate": day + "T12:00:00Z",
                         "canonicalUrl": {"url": "https://example.org/" + day}}}
            for day in ("2026-01-01", "2026-01-02")
        ]
        items, issues = monitor.fetch_press_items({
            "ticker": "DEMO", "sources": [{"type": "globenewswire_keyword", "url": "https://example.org"}]
        }, 8)
        self.assertEqual(len(items), 2)
        self.assertEqual(issues, ["globenewswire_keyword 403"])
        recent = monitor.fresh_press(items, set(), "2026-01-02T10:00:00+00:00")
        self.assertEqual([item.title for item in recent], ["2026-01-02"])


if __name__ == "__main__":
    unittest.main()
