"""Tests for known-rejection matcher (eval design step 2)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from eval.kr import (
    MESSY_KR_LABEL_FINDINGS,
    calibrate_kr_against_reviews,
    classify_finding,
    kr_hits_for_run,
    match_finding_to_kr,
)

ROOT = Path(__file__).resolve().parents[1]


def _load_a_run1():
    planted = json.loads((ROOT / "labels" / "planted.json").read_text())
    known = json.loads((ROOT / "labels" / "known_rejections.json").read_text())
    reviews = {}
    with open(ROOT / "labels" / "reviewed_a_run1.jsonl") as f:
        for line in f:
            row = json.loads(line)
            reviews[row["finding_id"]] = row
    findings = []
    for path in sorted((ROOT / "runs" / "a" / "run_1").glob("s*.json")):
        data = json.loads(path.read_text())
        for fin in data["findings"]:
            fin = dict(fin)
            fin["_screen"] = data["screen"]
            findings.append(fin)
    return findings, reviews, planted, known


class KrMatcherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.known = json.loads((ROOT / "labels" / "known_rejections.json").read_text())
        cls.planted = json.loads((ROOT / "labels" / "planted.json").read_text())
        cls.kr_screens = {kr["rejection_id"]: kr["screens"] for kr in cls.known}
        cls.findings, cls.reviews, _, _ = _load_a_run1()
        cls.by_id = {f["finding_id"]: f for f in cls.findings}

    def test_kr10_fires_on_s01_only(self):
        pale = {
            "finding_id": "x-s01-1",
            "element": "Revenue bar chart (Jan–Nov bars)",
            "problem": "Jan–Nov bars are an extremely pale blue that nearly vanishes.",
            "fix": "Use a mid-tone blue for the historical bars.",
        }
        self.assertEqual(
            match_finding_to_kr(pale, "s01", kr_screens=self.kr_screens),
            "kr-10",
        )
        self.assertIsNone(
            match_finding_to_kr(pale, "s02", kr_screens=self.kr_screens),
        )

    def test_planted_and_kr_counts_as_planted_only(self):
        finding = {
            "finding_id": "x-s01-conflict",
            "element": 'the "Outstanding" card with empty space below',
            "problem": "There is empty space below the card.",
            "fix": "Tighten the empty space.",
            "bbox": [844, 115, 272, 119],
        }
        issues = self.planted["s01"]["issues"]
        bucket, issue_id = classify_finding(
            finding,
            "s01",
            issues,
            kr_screens=self.kr_screens,
        )
        self.assertEqual(bucket, "planted")
        self.assertEqual(issue_id, "s01-p2")
        hits = kr_hits_for_run(
            [{**finding, "_screen": "s01"}],
            self.planted,
            known_rejections=self.known,
        )
        self.assertEqual(hits, [])

    def test_flat_gradient_hero_is_kr11(self):
        # Was a miss: designer rejected a1-s07-2 as colour-block placeholder (kr-11).
        fin = self.by_id["a1-s07-2"]
        self.assertEqual(
            match_finding_to_kr(fin, "s07", kr_screens=self.kr_screens),
            "kr-11",
        )

    def test_small_gray_uppercase_is_kr13(self):
        # Was a miss: a1-s11-5 says "small gray uppercase".
        fin = self.by_id["a1-s11-5"]
        self.assertEqual(
            match_finding_to_kr(fin, "s11", kr_screens=self.kr_screens),
            "kr-13",
        )

    def test_empty_space_requires_element_subject(self):
        # Passing mention next to totals alignment — not mainly empty space.
        fin = self.by_id["a1-s03-4"]
        self.assertIsNone(
            match_finding_to_kr(fin, "s03", kr_screens=self.kr_screens)
        )

    def test_empty_area_about_pagination_is_not_kr12(self):
        fin = self.by_id["a1-s02-6"]
        self.assertIsNone(
            match_finding_to_kr(fin, "s02", kr_screens=self.kr_screens)
        )

    def test_empty_space_finding_prefers_kr12_over_page_dots(self):
        # Element mentions page dots but the finding is about empty space.
        fin = self.by_id["a1-s07-6"]
        self.assertEqual(
            match_finding_to_kr(fin, "s07", kr_screens=self.kr_screens),
            "kr-12",
        )

    def test_calibrate_against_a_run1_reviews(self):
        stats = calibrate_kr_against_reviews(
            self.findings, self.reviews, self.planted, self.known
        )
        print(
            f"\nKR calibration (A run 1): "
            f"{stats['precision_num']}/{stats['precision_den']} KR flags "
            f"rejected by designer; "
            f"{stats['recall_num']}/{stats['recall_den']} KR-quoted rejects caught"
        )
        print(f"Messy labels (written rule still flags): {list(MESSY_KR_LABEL_FINDINGS)}")

        self.assertEqual(stats["recall_den"], 14)
        self.assertEqual(stats["recall_num"], 14)
        self.assertGreaterEqual(stats["precision_num"], 14)
        self.assertLessEqual(stats["precision_den"], 16)
        fps = [
            fid
            for fid in stats["kr_flags"]
            if fid not in stats["kr_flags_rejected_by_designer"]
        ]
        self.assertEqual(set(fps), set(MESSY_KR_LABEL_FINDINGS))

    def test_train_wrong_flags_do_not_return(self):
        cases = {
            "b3-s04-3": None,  # role pills; kebab only in fix
            "b3-s17-2": None,  # add(+) ; cart only in fix
            "a2-s07-6": "kr-12",  # empty gap, not dots
            "b3-s07-8": "kr-12",
            "b4-s07-8": "kr-12",
            "b2-s17-9": None,  # duplicate cart, not inactive tabs
            "b3-s17-6": None,
            "b4-s12-9": "kr-01",  # hamburger unclear (not kr-14)
        }
        for fid, expect in cases.items():
            fin = self._load(fid)
            got = match_finding_to_kr(fin, fin["_screen"], kr_screens=self.kr_screens)
            if expect is None:
                self.assertNotIn(got, {"kr-02", "kr-05", "kr-09", "kr-06", "kr-14"})
                if fid in ("b3-s04-3", "b3-s17-2", "b2-s17-9", "b3-s17-6"):
                    self.assertIsNone(got)
            else:
                self.assertEqual(got, expect, fid)

    def test_train_misses_now_caught(self):
        for fid, expect in {
            "a2-s07-2": "kr-11",
            "b3-s06-8": "kr-11",
            "a2-s11-5": "kr-13",
            "b1-s12-4": "kr-08",
            "b4-s15-4": "kr-02",
            "a3-s06-6": "kr-12",
            "a3-s13-6": "kr-12",
        }.items():
            fin = self._load(fid)
            self.assertEqual(
                match_finding_to_kr(fin, fin["_screen"], kr_screens=self.kr_screens),
                expect,
                fid,
            )

    def _load(self, fid: str):
        prompt, run, screen = fid[0], int(fid[1]), fid.split("-")[1]
        data = json.loads(
            (ROOT / "runs" / prompt / f"run_{run}" / f"{screen}.json").read_text()
        )
        for fin in data["findings"]:
            if fin["finding_id"] == fid:
                fin = dict(fin)
                fin["_screen"] = data["screen"]
                return fin
        raise KeyError(fid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
