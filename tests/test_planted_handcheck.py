"""Golden planted matches from the s01/s07/s11 × A1/B1 hand-check."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from eval.load import load_json, load_planted
from eval.planted import match_finding_to_planted

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = Path(__file__).resolve().parent / "goldens" / "planted_handcheck.json"


def _load_finding(side: str, screen: str, finding_id: str) -> dict:
    data = load_json(ROOT / "runs" / side / "run_1" / f"{screen}.json")
    for fin in data["findings"]:
        if fin["finding_id"] == finding_id:
            return fin
    raise KeyError(f"{finding_id} not in runs/{side}/run_1/{screen}.json")


class PlantedHandcheckGoldens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.goldens = json.loads(GOLDEN_PATH.read_text())
        cls.planted = load_planted(ROOT / "labels")

    def test_every_handchecked_finding(self):
        for case in self.goldens["findings"]:
            with self.subTest(case["finding_id"]):
                fin = _load_finding(case["side"], case["screen"], case["finding_id"])
                issues = self.planted[case["screen"]]["issues"]
                matched = match_finding_to_planted(fin, case["screen"], issues)
                got = matched[0] if matched else None
                # Known misses freeze current matcher output so a change is visible.
                want = case.get("frozen_matcher", case["expected"])
                self.assertEqual(got, want)

    def test_handcheck_summary_still_holds(self):
        """Recompute 13/14 / 13/14 against hand expected (not frozen)."""
        matches_made = 0
        matches_correct = 0
        real_hits = 0
        real_caught = 0
        for case in self.goldens["findings"]:
            fin = _load_finding(case["side"], case["screen"], case["finding_id"])
            issues = self.planted[case["screen"]]["issues"]
            matched = match_finding_to_planted(fin, case["screen"], issues)
            got = matched[0] if matched else None
            hand = case["expected"]
            if got is not None:
                matches_made += 1
                if got == hand:
                    matches_correct += 1
            if hand is not None:
                real_hits += 1
                if got == hand:
                    real_caught += 1
        self.assertEqual(matches_made, 14)
        self.assertEqual(matches_correct, 13)
        self.assertEqual(real_hits, 14)
        self.assertEqual(real_caught, 13)
        self.assertGreaterEqual(matches_correct / matches_made, 0.90)
        self.assertGreaterEqual(real_caught / real_hits, 0.90)


if __name__ == "__main__":
    unittest.main()
