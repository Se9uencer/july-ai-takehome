"""Step 3/5 metrics: planted recall, findings, KR, unscored, JSON."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from eval.errors import EvalError
from eval.load import require_prompt_dir
from eval.metrics import compare_metrics, format_metrics_report, result_to_json

ROOT = Path(__file__).resolve().parents[1]


class MetricsSmokeTests(unittest.TestCase):
    def test_expected_a_b_numbers(self):
        result = compare_metrics(
            ROOT / "runs" / "a",
            ROOT / "runs" / "b",
            ROOT / "labels",
        )
        cur = result["current"]
        cand = result["candidate"]

        self.assertEqual(
            [r.planted_hits for r in cur.runs],
            [43, 42, 41, 43, 44],
        )
        self.assertEqual(
            [r.planted_hits for r in cand.runs],
            [43, 45, 42, 42, 42],
        )
        self.assertEqual(
            [r.kr_count for r in cur.runs],
            [16, 15, 15, 13, 14],
        )
        self.assertEqual(
            [r.kr_count for r in cand.runs],
            [29, 33, 27, 27, 25],
        )
        self.assertEqual([r.total_findings for r in cur.runs], [120] * 5)
        # Unscored = findings matching neither planted nor KR (not 51 − planted hits).
        self.assertEqual(
            [r.unscored for r in cur.runs],
            [60, 59, 61, 61, 59],
        )
        self.assertEqual(
            [r.unscored for r in cand.runs],
            [114, 114, 117, 117, 121],
        )
        self.assertEqual(cur.min_planted_by_severity["P1"], 20)
        self.assertEqual(cur.max_planted_by_severity["P1"], 22)
        self.assertEqual(result["planted_total"], 51)
        self.assertEqual(result["n_screens"], 20)

        report = format_metrics_report(result)
        self.assertIn("Persona framing:", report)
        self.assertIn("## decision: KEEP", report)
        self.assertIn("recall margin: -2", report)
        self.assertIn("kr margin: -13.6", report)
        self.assertIn("59–61", report)  # unscored min–max on current
        self.assertIn("8–8/9", report)  # P0 min–max on current
        # Columns stay fixed-width: header and min–max KR cells share a column.
        header = next(line for line in report.splitlines() if line.startswith("run "))
        minmax = next(line for line in report.splitlines() if line.startswith("min–max"))
        self.assertEqual(len(header), len(minmax))
        self.assertNotIn("KR ", minmax)
        self.assertNotIn("unscored ", minmax)

        payload = result_to_json(result)
        self.assertEqual(payload["decision"]["decision"], "KEEP")
        self.assertEqual(payload["decision"]["recall_margin"], -2)
        self.assertEqual(payload["decision"]["kr_margin"], -13.6)
        self.assertEqual(payload["current"]["runs"][0]["unscored"], 60)


class PathErrorTests(unittest.TestCase):
    def test_missing_prompt_dir(self):
        with self.assertRaises(EvalError) as ctx:
            require_prompt_dir(ROOT / "runs" / "does_not_exist")
        self.assertIn("path not found", str(ctx.exception))

    def test_no_runs_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "c"
            empty.mkdir()
            with self.assertRaises(EvalError) as ctx:
                require_prompt_dir(empty)
            self.assertEqual(str(ctx.exception), f"no runs found in {empty}")

    def test_no_screen_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = Path(tmp) / "c"
            (prompt / "run_1").mkdir(parents=True)
            with self.assertRaises(EvalError) as ctx:
                require_prompt_dir(prompt)
            self.assertIn("no screen files", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
