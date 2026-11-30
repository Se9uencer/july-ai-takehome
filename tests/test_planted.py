"""Tests for overlap helper and planted matcher (eval design step 1)."""

from __future__ import annotations

import unittest

from eval.overlap import overlap_ratio
from eval.planted import (
    OVERLAP_THRESHOLD,
    match_finding_to_planted,
    planted_hits_for_run,
)


class OverlapTests(unittest.TestCase):
    def test_identical_boxes(self):
        box = [10, 20, 100, 50]
        self.assertEqual(overlap_ratio(box, box), 1.0)

    def test_small_box_fully_inside_large(self):
        # Containment → ratio 1.0 (intersection equals the smaller area).
        small = [10, 10, 20, 20]
        large = [0, 0, 100, 100]
        self.assertEqual(overlap_ratio(small, large), 1.0)

    def test_exactly_half_of_smaller(self):
        # Same height; half the width of the smaller box overlaps.
        a = [0, 0, 100, 20]
        b = [50, 0, 100, 20]  # intersection 50*20=1000; min area=2000 → 0.5
        self.assertAlmostEqual(overlap_ratio(a, b), 0.5)

    def test_no_overlap(self):
        a = [0, 0, 10, 10]
        b = [20, 20, 10, 10]
        self.assertEqual(overlap_ratio(a, b), 0.0)

    def test_null_bbox(self):
        self.assertEqual(overlap_ratio(None, [0, 0, 10, 10]), 0.0)


class PlantedMatcherTests(unittest.TestCase):
    def setUp(self):
        self.export_issue = {
            "issue_id": "s01-p1",
            "element": 'the "Export" button',
            "bbox": [100, 100, 80, 40],
            "severity": "P0",
        }
        self.close_issue = {
            "issue_id": "s07-p2",
            "element": "the close (×) button",
            "bbox": [704, 100, 44, 44],
            "severity": "P1",
        }
        self.planted = {
            "s01": {"issues": [self.export_issue]},
            "s07": {"issues": [self.close_issue]},
        }

    def test_clear_match(self):
        finding = {
            "element": 'the "Export" button in the header',
            "bbox": [100, 100, 80, 40],
        }
        matched = match_finding_to_planted(finding, "s01", [self.export_issue])
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], "s01-p1")
        self.assertGreaterEqual(matched[1], OVERLAP_THRESHOLD)

    def test_near_miss_low_overlap_gets_no_credit(self):
        # Boxes barely graze: intersection is small relative to either area.
        finding = {
            "element": 'the "Export" button',
            "bbox": [175, 100, 80, 40],  # 5px horizontal overlap → 5*40=200
        }
        # planted area 3200, finding 3200, inter 200 → ratio 200/3200 = 0.0625
        matched = match_finding_to_planted(finding, "s01", [self.export_issue])
        self.assertIsNone(matched)
        self.assertLess(
            overlap_ratio(finding["bbox"], self.export_issue["bbox"]),
            OVERLAP_THRESHOLD,
        )

    def test_two_findings_on_one_issue_count_once(self):
        findings = [
            {
                "_screen": "s01",
                "element": 'the "Export" button',
                "bbox": [100, 100, 80, 40],
            },
            {
                "_screen": "s01",
                "element": 'header "Export" control',
                "bbox": [105, 102, 70, 36],
            },
        ]
        hits = planted_hits_for_run(findings, self.planted)
        self.assertEqual(hits, {"s01-p1"})

    def test_close_button_unquoted_tokens(self):
        finding = {
            "element": "close (×) control top-right",
            "bbox": [704, 100, 44, 44],
        }
        matched = match_finding_to_planted(finding, "s07", [self.close_issue])
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], "s07-p2")

    def test_quote_must_appear_in_element(self):
        finding = {
            "element": "the primary header action",
            "bbox": [100, 100, 80, 40],
        }
        matched = match_finding_to_planted(finding, "s01", [self.export_issue])
        self.assertIsNone(matched)

    def test_highest_overlap_wins_when_two_issues_fit(self):
        # Same label length; finding box aligns with s01-p1 only.
        other = {
            "issue_id": "s01-p2",
            "element": 'the "Export" card',
            "bbox": [200, 200, 80, 40],
            "severity": "P1",
        }
        finding = {
            "element": 'the "Export" button',
            "bbox": [100, 100, 80, 40],
        }
        matched = match_finding_to_planted(
            finding, "s01", [self.export_issue, other]
        )
        self.assertEqual(matched[0], "s01-p1")
        self.assertEqual(matched[1], 1.0)

    def test_longer_matching_label_beats_parent_card(self):
        # s13: whole Pro card, tiny $20 price, and truncated feature line.
        pro_card = {
            "issue_id": "s13-p2",
            "element": 'the "Pro" plan card',
            "bbox": [547, 253, 347, 362],
            "severity": "hygiene",
        }
        price = {
            "issue_id": "s13-p3",
            "element": 'the Pro price "$20"',
            "bbox": [575, 318, 26, 17],
            "severity": "P1",
        }
        feature = {
            "issue_id": "s13-p4",
            "element": 'the "Unlimited preview deployments" feature',
            "bbox": [599, 506, 64, 20],
            "severity": "P1",
        }
        issues = [pro_card, price, feature]

        price_finding = {
            "element": 'Pro price "$20 / month"',
            "bbox": [575, 318, 80, 20],
        }
        matched_price = match_finding_to_planted(price_finding, "s13", issues)
        self.assertEqual(matched_price[0], "s13-p3")

        feature_finding = {
            "element": 'Pro feature "Unlimit..."',
            "bbox": [599, 506, 64, 20],
        }
        matched_feature = match_finding_to_planted(feature_finding, "s13", issues)
        self.assertEqual(matched_feature[0], "s13-p4")

    def test_truncated_finding_label_prefix_match(self):
        issue = {
            "issue_id": "s02-p2",
            "element": 'the "Partially paid" tab',
            "bbox": [100, 100, 120, 40],
            "severity": "P1",
            "kind": "truncated_label",
        }
        finding = {
            "element": 'the "Partiall..." tab',
            "bbox": [100, 100, 120, 40],
        }
        matched = match_finding_to_planted(finding, "s02", [issue])
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], "s02-p2")

    def test_planted_ellipsis_label_matches_finding(self):
        issue = {
            "issue_id": "s15-p2",
            "element": 'the hero subtitle "Stackhouse builds, previews and deploys…"',
            "bbox": [100, 100, 400, 40],
            "severity": "P1",
        }
        finding = {
            "element": 'hero subtitle "Stackhouse builds, previews and deploys..."',
            "bbox": [100, 100, 400, 40],
        }
        matched = match_finding_to_planted(finding, "s15", [issue])
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], "s15-p2")

    def test_quoted_label_in_finding_beats_longer_unquoted(self):
        # s15: "Failed" is quoted in the finding; api-gateway is longer but not.
        row = {
            "issue_id": "s15-p1",
            "element": 'the "api-gateway" project row',
            "bbox": [269, 392, 687, 68],
            "severity": "hygiene",
        }
        failed = {
            "issue_id": "s15-p3",
            "element": 'the "Failed" status badge',
            "bbox": [837, 416, 53, 21],
            "severity": "P1",
        }
        finding = {
            "element": '"Failed" status badge on the api-gateway row',
            "bbox": [836, 415, 54, 22],
        }
        matched = match_finding_to_planted(finding, "s15", [row, failed])
        self.assertEqual(matched[0], "s15-p3")

    def test_two_word_prefix_matches_delivery_fee_note(self):
        # s19-p2: finding has no quote; first two words of planted label appear.
        issue = {
            "issue_id": "s19-p2",
            "element": 'the delivery fee note "Delivery fee is charged…"',
            "bbox": [40, 1040, 700, 70],
            "severity": "P1",
        }
        finding = {
            "element": "Delivery fee helper note",
            "bbox": [40, 1042, 700, 64],
        }
        matched = match_finding_to_planted(finding, "s19", [issue])
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], "s19-p2")


if __name__ == "__main__":
    unittest.main()
