"""SWITCH / KEEP decision tests (fake numbers + real-run smoke)."""

from __future__ import annotations

import unittest
from pathlib import Path

from eval.decision import decide_from_hit_lists, decide_switch_keep
from eval.metrics import compare_metrics

ROOT = Path(__file__).resolve().parents[1]


class DecisionFakeTests(unittest.TestCase):
    def test_switch_when_both_gates_pass(self):
        # candidate worst (46) > current best (44); candidate mean KR lower
        d = decide_from_hit_lists(
            current_planted_hits=[40, 42, 44],
            candidate_planted_hits=[46, 47, 48],
            current_kr_counts=[16, 15, 14],
            candidate_kr_counts=[10, 11, 12],
        )
        self.assertEqual(d.decision, "SWITCH")
        self.assertEqual(d.recall_margin, 2)  # 46 - 44
        self.assertAlmostEqual(d.kr_margin, 4.0)  # 15 - 11
        self.assertEqual(d.failed_gates, ())

    def test_keep_on_recall_gate(self):
        # candidate worst (43) does not beat current best (44); KR is fine
        d = decide_from_hit_lists(
            current_planted_hits=[40, 42, 44],
            candidate_planted_hits=[43, 45, 46],
            current_kr_counts=[16, 15, 14],
            candidate_kr_counts=[10, 11, 12],
        )
        self.assertEqual(d.decision, "KEEP")
        self.assertEqual(d.recall_margin, -1)  # 43 - 44
        self.assertTrue(d.kr_pass)
        self.assertEqual(d.failed_gates, ("recall",))

    def test_keep_on_kr_gate(self):
        # recall passes; candidate mean KR higher → KEEP
        d = decide_from_hit_lists(
            current_planted_hits=[40, 42, 44],
            candidate_planted_hits=[46, 47, 48],
            current_kr_counts=[10, 10, 10],
            candidate_kr_counts=[12, 12, 12],
        )
        self.assertEqual(d.decision, "KEEP")
        self.assertEqual(d.recall_margin, 2)
        self.assertAlmostEqual(d.kr_margin, -2.0)  # 10 - 12
        self.assertEqual(d.failed_gates, ("kr",))

    def test_keep_when_candidate_min_equals_current_max(self):
        # tie on recall → KEEP (must be strictly greater)
        d = decide_from_hit_lists(
            current_planted_hits=[40, 42, 44],
            candidate_planted_hits=[44, 45, 46],
            current_kr_counts=[16, 15, 14],
            candidate_kr_counts=[10, 11, 12],
        )
        self.assertEqual(d.decision, "KEEP")
        self.assertEqual(d.recall_margin, 0)
        self.assertFalse(d.recall_pass)
        self.assertTrue(d.kr_pass)
        self.assertEqual(d.failed_gates, ("recall",))

    def test_equal_kr_means_still_allows_switch(self):
        # KR means exactly equal → kr gate passes (≥); recall strict pass → SWITCH
        d = decide_from_hit_lists(
            current_planted_hits=[40, 42, 44],
            candidate_planted_hits=[46, 47, 48],
            current_kr_counts=[12, 12, 12],
            candidate_kr_counts=[12, 12, 12],
        )
        self.assertEqual(d.decision, "SWITCH")
        self.assertEqual(d.recall_margin, 2)
        self.assertAlmostEqual(d.kr_margin, 0.0)
        self.assertTrue(d.kr_pass)
        self.assertEqual(d.failed_gates, ())


class DecisionRealDataTests(unittest.TestCase):
    def test_real_a_vs_b_is_keep_both_gates(self):
        result = compare_metrics(
            ROOT / "runs" / "a",
            ROOT / "runs" / "b",
            ROOT / "labels",
        )
        d = result["decision"]
        self.assertEqual(d.decision, "KEEP")
        # candidate min 42 − current max 44
        self.assertEqual(d.recall_margin, -2)
        # current mean 14.6 − candidate mean 28.2
        self.assertAlmostEqual(d.kr_margin, -13.6, places=1)
        self.assertEqual(d.failed_gates, ("recall", "kr"))


if __name__ == "__main__":
    unittest.main()
