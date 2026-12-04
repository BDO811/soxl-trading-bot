"""Smoke tests for manual-quote paper simulator."""
import os
import tempfile
import unittest
from pathlib import Path
import paper_bot


class PaperBotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.original_db = paper_bot.DB
        paper_bot.DB = Path(self.tmp.name) / "state.sqlite3"
        paper_bot.init()

    def tearDown(self):
        paper_bot.DB = self.original_db
        self.tmp.cleanup()

    def test_rounding(self):
        self.assertEqual(paper_bot.cents("40.125"), 4013)
        self.assertEqual(paper_bot.cents("40.12"), 4012)

    def test_buy_and_sell_cycle(self):
        with paper_bot.connect() as db:
            db.execute("UPDATE settings SET running=1 WHERE id=1")
        paper_bot.tick("40.12")
        first = paper_bot.status()["cycles"][0]
        self.assertEqual(first["buy"], 4002)
        self.assertEqual(first["sell"], 4102)
        paper_bot.tick("40.02")
        self.assertEqual(paper_bot.status()["cycles"][0]["state"], "waiting_sell")
        paper_bot.tick("41.02")
        s = paper_bot.status()
        self.assertEqual(s["gross_profit_cents"], 100000)
        self.assertEqual(s["cycles"][0]["state"], "waiting_buy")
        self.assertEqual(s["cycles"][1]["state"], "complete")

    def test_pause_prevents_new_cycles(self):
        paper_bot.tick("40.12")
        self.assertEqual(paper_bot.status()["cycles"], [])


if __name__ == "__main__":
    unittest.main()
