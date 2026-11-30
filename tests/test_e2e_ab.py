"""End-to-end golden: compare runs/a vs runs/b (LOCKED numbers)."""

from __future__ import annotations

import unittest
from pathlib import Path

from eval.metrics import compare_metrics

ROOT = Path(__file__).resolve().parents[1]


class AVsBEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = compare_metrics(
            ROOT / "runs" / "a",
            ROOT / "runs" / "b",
            ROOT / "labels",
        )

    def test_planted_hits_per_run(self):
        cur = self.result["current"]
        cand = self.result["candidate"]
        self.assertEqual(
            [r.planted_hits for r in cur.runs],
            [43, 42, 41, 43, 44],
        )
        self.assertEqual(
            [r.planted_hits for r in cand.runs],
            [43, 45, 42, 42, 42],
        )

    def test_kr_counts_per_run(self):
        cur = self.result["current"]
        cand = self.result["candidate"]
        self.assertEqual(
            [r.kr_count for r in cur.runs],
            [16, 15, 15, 13, 14],
        )
        self.assertEqual(
            [r.kr_count for r in cand.runs],
            [29, 33, 27, 27, 25],
        )

    def test_decision_keep_with_margins(self):
        d = self.result["decision"]
        self.assertEqual(d.decision, "KEEP")
        self.assertEqual(d.recall_margin, -2)
        self.assertAlmostEqual(d.kr_margin, -13.6, places=1)
        self.assertEqual(d.failed_gates, ("recall", "kr"))


if __name__ == "__main__":
    unittest.main()
