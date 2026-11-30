"""Per-run and aggregate metrics for current vs candidate."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

from eval.kr import classify_finding, load_kr_meta
from eval.load import (
    load_known_rejections,
    load_planted,
    load_run_findings,
    require_labels_dir,
    require_prompt_dir,
)


SEVERITIES = ("P0", "P1", "hygiene")


@dataclass(frozen=True)
class RunMetrics:
    run_name: str
    total_findings: int
    findings_per_screen: float
    planted_hits: int
    planted_total: int
    planted_recall_pct: float
    planted_by_severity: dict[str, tuple[int, int]]  # sev -> (hits, total)
    kr_count: int
    unscored: int  # findings that matched neither planted nor KR


@dataclass(frozen=True)
class SideMetrics:
    label: str
    runs: list[RunMetrics]
    mean_total_findings: float
    min_total_findings: int
    max_total_findings: int
    mean_findings_per_screen: float
    min_findings_per_screen: float
    max_findings_per_screen: float
    mean_planted_hits: float
    min_planted_hits: int
    max_planted_hits: int
    mean_planted_recall_pct: float
    min_planted_recall_pct: float
    max_planted_recall_pct: float
    mean_kr_count: float
    min_kr_count: int
    max_kr_count: int
    mean_unscored: float
    min_unscored: int
    max_unscored: int
    mean_planted_by_severity: dict[str, tuple[float, int]]  # sev -> (mean hits, total)
    min_planted_by_severity: dict[str, int]
    max_planted_by_severity: dict[str, int]


def planted_totals_by_severity(planted: dict[str, Any]) -> dict[str, int]:
    totals = {sev: 0 for sev in SEVERITIES}
    for screen in planted.values():
        for issue in screen.get("issues") or []:
            sev = issue.get("severity")
            if sev in totals:
                totals[sev] += 1
    return totals


def planted_total_count(planted: dict[str, Any]) -> int:
    return sum(len(s.get("issues") or []) for s in planted.values())


def screen_count(planted: dict[str, Any]) -> int:
    return len(planted)


def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def compute_run_metrics(
    findings: Sequence[dict[str, Any]],
    planted: dict[str, Any],
    known_rejections: Sequence[dict[str, Any]],
    *,
    run_name: str,
    n_screens: Optional[int] = None,
) -> RunMetrics:
    n_screens = n_screens or screen_count(planted)
    sev_totals = planted_totals_by_severity(planted)
    sev_of: dict[str, str] = {}
    for screen in planted.values():
        for issue in screen.get("issues") or []:
            sev_of[issue["issue_id"]] = issue.get("severity") or "other"

    kr_screens = load_kr_meta(known_rejections)
    unique_planted: set[str] = set()
    hits_by_sev = {sev: 0 for sev in SEVERITIES}
    kr_count = 0
    unscored = 0

    for finding in findings:
        screen = finding.get("_screen") or finding.get("screen")
        if not screen:
            unscored += 1
            continue
        issues = (planted.get(screen) or {}).get("issues") or []
        bucket, matched_id = classify_finding(
            finding,
            screen,
            issues,
            kr_screens=kr_screens,
        )
        if bucket == "planted" and matched_id:
            if matched_id not in unique_planted:
                unique_planted.add(matched_id)
                sev = sev_of.get(matched_id)
                if sev in hits_by_sev:
                    hits_by_sev[sev] += 1
        elif bucket == "kr":
            kr_count += 1
        else:
            unscored += 1

    planted_n = planted_total_count(planted)
    total = len(findings)
    per_screen = total / n_screens if n_screens else 0.0
    recall_pct = 100.0 * len(unique_planted) / planted_n if planted_n else 0.0

    return RunMetrics(
        run_name=run_name,
        total_findings=total,
        findings_per_screen=per_screen,
        planted_hits=len(unique_planted),
        planted_total=planted_n,
        planted_recall_pct=recall_pct,
        planted_by_severity={
            sev: (hits_by_sev[sev], sev_totals[sev]) for sev in SEVERITIES
        },
        kr_count=kr_count,
        unscored=unscored,
    )


def compute_side_metrics(
    prompt_dir: Path,
    planted: dict[str, Any],
    known_rejections: Sequence[dict[str, Any]],
    *,
    label: str,
) -> SideMetrics:
    runs: list[RunMetrics] = []
    n_screens = screen_count(planted)
    for run_dir in require_prompt_dir(prompt_dir):
        findings = load_run_findings(run_dir)
        runs.append(
            compute_run_metrics(
                findings,
                planted,
                known_rejections,
                run_name=run_dir.name,
                n_screens=n_screens,
            )
        )

    totals = [r.total_findings for r in runs]
    per_screen = [r.findings_per_screen for r in runs]
    planted_hits = [r.planted_hits for r in runs]
    recalls = [r.planted_recall_pct for r in runs]
    krs = [r.kr_count for r in runs]
    unscored = [r.unscored for r in runs]

    mean_sev: dict[str, tuple[float, int]] = {}
    min_sev: dict[str, int] = {}
    max_sev: dict[str, int] = {}
    for sev in SEVERITIES:
        hits = [r.planted_by_severity[sev][0] for r in runs]
        total = runs[0].planted_by_severity[sev][1] if runs else 0
        mean_sev[sev] = (_mean(hits), total)
        min_sev[sev] = min(hits)
        max_sev[sev] = max(hits)

    return SideMetrics(
        label=label,
        runs=runs,
        mean_total_findings=_mean(totals),
        min_total_findings=min(totals),
        max_total_findings=max(totals),
        mean_findings_per_screen=_mean(per_screen),
        min_findings_per_screen=min(per_screen),
        max_findings_per_screen=max(per_screen),
        mean_planted_hits=_mean(planted_hits),
        min_planted_hits=min(planted_hits),
        max_planted_hits=max(planted_hits),
        mean_planted_recall_pct=_mean(recalls),
        min_planted_recall_pct=min(recalls),
        max_planted_recall_pct=max(recalls),
        mean_kr_count=_mean(krs),
        min_kr_count=min(krs),
        max_kr_count=max(krs),
        mean_unscored=_mean(unscored),
        min_unscored=min(unscored),
        max_unscored=max(unscored),
        mean_planted_by_severity=mean_sev,
        min_planted_by_severity=min_sev,
        max_planted_by_severity=max_sev,
    )


def compare_metrics(
    current_dir: Path,
    candidate_dir: Path,
    labels_dir: Path,
) -> dict[str, Any]:
    from eval.decision import decide_switch_keep

    require_labels_dir(labels_dir)
    planted = load_planted(labels_dir)
    known = load_known_rejections(labels_dir)
    current = compute_side_metrics(
        current_dir, planted, known, label="current"
    )
    candidate = compute_side_metrics(
        candidate_dir, planted, known, label="candidate"
    )
    return {
        "current": current,
        "candidate": candidate,
        "delta_mean_findings": candidate.mean_total_findings - current.mean_total_findings,
        "delta_mean_findings_per_screen": (
            candidate.mean_findings_per_screen - current.mean_findings_per_screen
        ),
        "delta_mean_planted_hits": candidate.mean_planted_hits - current.mean_planted_hits,
        "delta_mean_kr_count": candidate.mean_kr_count - current.mean_kr_count,
        "delta_mean_unscored": candidate.mean_unscored - current.mean_unscored,
        "n_screens": screen_count(planted),
        "planted_total": planted_total_count(planted),
        "decision": decide_switch_keep(current, candidate),
    }


def _fmt1(x: float) -> str:
    return f"{x:.1f}"


def _sev_range(side: SideMetrics, sev: str) -> str:
    total = side.mean_planted_by_severity[sev][1]
    lo = side.min_planted_by_severity[sev]
    hi = side.max_planted_by_severity[sev]
    return f"{lo}–{hi}/{total}"


def _sev_hits(hits: float | int, total: int) -> str:
    if isinstance(hits, float):
        return f"{_fmt1(hits)}/{total}"
    return f"{hits}/{total}"


def _side_table_rows(side: SideMetrics, planted_total: int) -> list[list[str]]:
    """Build header + data rows as cell lists (no padding yet)."""
    rows: list[list[str]] = [
        [
            "run",
            "findings",
            "/screen",
            "planted",
            "recall%",
            "P0",
            "P1",
            "hyg",
            "KR",
            "unscored",
        ]
    ]
    for r in side.runs:
        p0h, p0t = r.planted_by_severity["P0"]
        p1h, p1t = r.planted_by_severity["P1"]
        hh, ht = r.planted_by_severity["hygiene"]
        rows.append(
            [
                r.run_name,
                str(r.total_findings),
                _fmt1(r.findings_per_screen),
                f"{r.planted_hits}/{r.planted_total}",
                _fmt1(r.planted_recall_pct),
                _sev_hits(p0h, p0t),
                _sev_hits(p1h, p1t),
                _sev_hits(hh, ht),
                str(r.kr_count),
                str(r.unscored),
            ]
        )
    p0t = side.mean_planted_by_severity["P0"][1]
    p1t = side.mean_planted_by_severity["P1"][1]
    ht = side.mean_planted_by_severity["hygiene"][1]
    rows.append(
        [
            "mean",
            _fmt1(side.mean_total_findings),
            _fmt1(side.mean_findings_per_screen),
            f"{_fmt1(side.mean_planted_hits)}/{planted_total}",
            _fmt1(side.mean_planted_recall_pct),
            _sev_hits(side.mean_planted_by_severity["P0"][0], p0t),
            _sev_hits(side.mean_planted_by_severity["P1"][0], p1t),
            _sev_hits(side.mean_planted_by_severity["hygiene"][0], ht),
            _fmt1(side.mean_kr_count),
            _fmt1(side.mean_unscored),
        ]
    )
    rows.append(
        [
            "min–max",
            f"{side.min_total_findings}–{side.max_total_findings}",
            f"{_fmt1(side.min_findings_per_screen)}–{_fmt1(side.max_findings_per_screen)}",
            f"{side.min_planted_hits}–{side.max_planted_hits}/{planted_total}",
            f"{_fmt1(side.min_planted_recall_pct)}–{_fmt1(side.max_planted_recall_pct)}",
            _sev_range(side, "P0"),
            _sev_range(side, "P1"),
            _sev_range(side, "hygiene"),
            f"{side.min_kr_count}–{side.max_kr_count}",
            f"{side.min_unscored}–{side.max_unscored}",
        ]
    )
    return rows


def _column_widths(row_groups: Sequence[Sequence[Sequence[str]]]) -> list[int]:
    n_cols = len(row_groups[0][0])
    widths = [0] * n_cols
    for rows in row_groups:
        for row in rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))
    return widths


def _format_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    # First column left-aligned; the rest right-aligned under their headers.
    parts = [f"{cells[0]:<{widths[0]}}"]
    for cell, width in zip(cells[1:], widths[1:]):
        parts.append(f"{cell:>{width}}")
    return " ".join(parts)


def format_metrics_report(result: dict[str, Any]) -> str:
    """Plain-text table for current vs candidate, ending in SWITCH/KEEP."""
    from eval.decision import format_decision

    cur: SideMetrics = result["current"]
    cand: SideMetrics = result["candidate"]
    n_screens = result["n_screens"]
    planted_total = result["planted_total"]
    lines: list[str] = []

    lines.append("Persona framing: the designer is the taste we capture.")
    lines.append("The host (user + coding agent) acts on findings.")
    lines.append("Wrong findings that match known rejections break that taste.")
    lines.append("Other non-planted findings are unscored.")
    lines.append("")

    cur_rows = _side_table_rows(cur, planted_total)
    cand_rows = _side_table_rows(cand, planted_total)
    widths = _column_widths([cur_rows, cand_rows])

    def side_block(label: str, rows: list[list[str]]) -> None:
        lines.append(f"## {label}")
        for row in rows:
            lines.append(_format_table_row(row, widths))
        lines.append("")

    side_block(cur.label, cur_rows)
    side_block(cand.label, cand_rows)

    lines.append("## deltas (candidate − current)")
    lines.append(
        f"mean findings/run: {_fmt1(result['delta_mean_findings'])} "
        f"(per screen: {_fmt1(result['delta_mean_findings_per_screen'])}, "
        f"{n_screens} screens)"
    )
    lines.append(f"mean planted hits: {_fmt1(result['delta_mean_planted_hits'])}")
    lines.append(f"mean KR count: {_fmt1(result['delta_mean_kr_count'])}")
    lines.append(f"mean unscored: {_fmt1(result['delta_mean_unscored'])}")
    lines.append("")
    lines.append(format_decision(result["decision"]))
    return "\n".join(lines)


def _side_to_json(side: SideMetrics, planted_total: int) -> dict[str, Any]:
    runs = []
    for r in side.runs:
        runs.append(
            {
                "run": r.run_name,
                "total_findings": r.total_findings,
                "findings_per_screen": round(r.findings_per_screen, 1),
                "planted_hits": r.planted_hits,
                "planted_total": r.planted_total,
                "planted_recall_pct": round(r.planted_recall_pct, 1),
                "planted_by_severity": {
                    sev: {"hits": hits, "total": total}
                    for sev, (hits, total) in r.planted_by_severity.items()
                },
                "kr_count": r.kr_count,
                "unscored": r.unscored,
            }
        )
    return {
        "label": side.label,
        "runs": runs,
        "mean": {
            "total_findings": round(side.mean_total_findings, 1),
            "findings_per_screen": round(side.mean_findings_per_screen, 1),
            "planted_hits": round(side.mean_planted_hits, 1),
            "planted_total": planted_total,
            "planted_recall_pct": round(side.mean_planted_recall_pct, 1),
            "planted_by_severity": {
                sev: {"hits": round(hits, 1), "total": total}
                for sev, (hits, total) in side.mean_planted_by_severity.items()
            },
            "kr_count": round(side.mean_kr_count, 1),
            "unscored": round(side.mean_unscored, 1),
        },
        "min": {
            "total_findings": side.min_total_findings,
            "findings_per_screen": round(side.min_findings_per_screen, 1),
            "planted_hits": side.min_planted_hits,
            "planted_recall_pct": round(side.min_planted_recall_pct, 1),
            "planted_by_severity": dict(side.min_planted_by_severity),
            "kr_count": side.min_kr_count,
            "unscored": side.min_unscored,
        },
        "max": {
            "total_findings": side.max_total_findings,
            "findings_per_screen": round(side.max_findings_per_screen, 1),
            "planted_hits": side.max_planted_hits,
            "planted_recall_pct": round(side.max_planted_recall_pct, 1),
            "planted_by_severity": dict(side.max_planted_by_severity),
            "kr_count": side.max_kr_count,
            "unscored": side.max_unscored,
        },
    }


def result_to_json(result: dict[str, Any]) -> dict[str, Any]:
    """Serialize compare_metrics output for --json."""
    from eval.decision import DecisionResult

    planted_total = result["planted_total"]
    decision: DecisionResult = result["decision"]
    return {
        "n_screens": result["n_screens"],
        "planted_total": planted_total,
        "current": _side_to_json(result["current"], planted_total),
        "candidate": _side_to_json(result["candidate"], planted_total),
        "deltas": {
            "mean_findings": round(result["delta_mean_findings"], 1),
            "mean_findings_per_screen": round(
                result["delta_mean_findings_per_screen"], 1
            ),
            "mean_planted_hits": round(result["delta_mean_planted_hits"], 1),
            "mean_kr_count": round(result["delta_mean_kr_count"], 1),
            "mean_unscored": round(result["delta_mean_unscored"], 1),
        },
        "decision": {
            "decision": decision.decision,
            "recall_margin": decision.recall_margin,
            "kr_margin": round(decision.kr_margin, 1),
            "recall_pass": decision.recall_pass,
            "kr_pass": decision.kr_pass,
            "failed_gates": list(decision.failed_gates),
        },
    }


def write_json_report(result: dict[str, Any], path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result_to_json(result), indent=2) + "\n")
