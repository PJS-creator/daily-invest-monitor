import unittest
from unittest.mock import patch
from datetime import datetime
import monitor as m

class Delivery(unittest.TestCase):
    def test_market_clock(self):
        self.assertEqual(m.sessions(datetime.fromisoformat("2026-12-28T20:59:59+00:00")), ("2026-12-23","2026-12-24"))
        self.assertEqual(m.sessions(datetime.fromisoformat("2026-12-28T21:00:00+00:00")), ("2026-12-24","2026-12-28"))
        self.assertEqual(m.sessions(datetime.fromisoformat("2026-12-24T18:00:00+00:00"))[-1], "2026-12-24")

    def test_bar(self):
        with self.assertRaises(ValueError):
            m.checked_bar(dict(Open=4, High=6, Low=3, Close=7, Volume=5))

    def test_readback(self):
        state = {"discussion_id": "test"}
        empty={"node":{"comments":{"nodes":[]}}}
        saved={"node":{"comments":{"nodes":[{"body":"new"}]}}}
        with patch.object(m,"github_graphql",side_effect=[empty,saved,saved]), patch.object(m,"add_discussion_comment") as post:
            m.post_report_to_discussions(state,"new")
            m.post_report_to_discussions(state,"new")
            self.assertEqual(post.call_count,1)
        with patch.object(m,"github_graphql",return_value=empty), patch.object(m,"add_discussion_comment"):
            with self.assertRaises(RuntimeError):
                m.post_report_to_discussions(state,"new")
