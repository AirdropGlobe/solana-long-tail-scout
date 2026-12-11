import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scout.agent import ScoutAgent, parse_intent
from scout.fixtures import SAMPLE_ROWS
from scout.scoring import WEIGHTS, is_excluded, score_row


class ScoringTests(unittest.TestCase):
    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0)

    def test_stablecoin_excluded(self):
        stable = [row for row in SAMPLE_ROWS if row["symbol"] == "usdc"][0]
        self.assertEqual(is_excluded(stable), "stablecoin")

    def test_scores_bounded(self):
        for row in SAMPLE_ROWS:
            scored = score_row(row)
            self.assertGreaterEqual(scored["score"], 0)
            self.assertLessEqual(scored["score"], 100)
            for value in scored["components"].values():
                self.assertGreaterEqual(value, 0)
                self.assertLessEqual(value, 100)

    def test_pump_gets_chase_flag(self):
        meme = [row for row in SAMPLE_ROWS if row["symbol"] == "smeme"][0]
        flags = " ".join(score_row(meme)["flags"])
        self.assertIn("chase risk", flags)


class IntentTests(unittest.TestCase):
    def test_micro_defi(self):
        intent = parse_intent("find 3 micro cap defi tokens on solana")
        self.assertEqual(intent["count"], 3)
        self.assertEqual(intent["max_mcap"], 50_000_000)
        self.assertEqual(intent["theme"], "defi")

    def test_default(self):
        intent = parse_intent("solana tokens")
        self.assertEqual(intent["count"], 5)


class DemoRunTests(unittest.TestCase):
    def test_demo_run_shape(self):
        report = ScoutAgent().run("find 3 undervalued solana tokens", mode="demo")
        self.assertEqual(report["mode"], "demo")
        self.assertEqual(len(report["picks"]), 3)
        self.assertIn("CoinGecko", report["attribution"])
        scores = [pick["score"] for pick in report["picks"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        symbols = [pick["symbol"] for pick in report["picks"]]
        self.assertNotIn("USDC", symbols)


if __name__ == "__main__":
    unittest.main()
