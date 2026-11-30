"""SWITCH / KEEP decision (step 4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from eval.metrics import SideMetrics, _fmt1

Decision = Literal["SWITCH", "KEEP"]

GATE_WHY = (
    "A wrong SWITCH is costly, so recall is strict "
    "(candidate worst run vs current best). "
    "KR only compares means: the recall gate already guards against a bad switch, "
    "and KR just checks the candidate isn't worse at breaking the designer's taste."
)


@dataclass(frozen=True)
class DecisionResult:
    decision: Decision
    recall_margin: int
    kr_margin: float
    recall_pass: bool
    kr_pass: bool
    failed_gates: tuple[str, ...]


def decide_switch_keep(
    current: SideMetrics,
    candidate: SideMetrics,
) -> DecisionResult:
    """
    SWITCH only if both gates pass:
      recall: candidate.min_planted_hits > current.max_planted_hits
      kr:     candidate.mean_kr_count <= current.mean_kr_count

    Margins are signed so positive always means the candidate did better.
    """
    recall_margin = candidate.min_planted_hits - current.max_planted_hits
    kr_margin = current.mean_kr_count - candidate.mean_kr_count
    recall_pass = recall_margin > 0
    kr_pass = kr_margin >= 0

    failed: list[str] = []
    if not recall_pass:
        failed.append("recall")
    if not kr_pass:
        failed.append("kr")

    decision: Decision = "SWITCH" if (recall_pass and kr_pass) else "KEEP"
    return DecisionResult(
        decision=decision,
        recall_margin=recall_margin,
        kr_margin=kr_margin,
        recall_pass=recall_pass,
        kr_pass=kr_pass,
        failed_gates=tuple(failed),
    )


def decide_from_hit_lists(
    current_planted_hits: Sequence[int],
    candidate_planted_hits: Sequence[int],
    current_kr_counts: Sequence[float],
    candidate_kr_counts: Sequence[float],
) -> DecisionResult:
    """Decision from raw per-run lists (for unit tests with fake numbers)."""
    current = _side_from_lists("current", current_planted_hits, current_kr_counts)
    candidate = _side_from_lists("candidate", candidate_planted_hits, candidate_kr_counts)
    return decide_switch_keep(current, candidate)


def _side_from_lists(
    label: str,
    planted_hits: Sequence[int],
    kr_counts: Sequence[float],
) -> SideMetrics:
    hits = list(planted_hits)
    krs = [float(x) for x in kr_counts]
    mean_hits = sum(hits) / len(hits)
    mean_kr = sum(krs) / len(krs)
    return SideMetrics(
        label=label,
        runs=[],
        mean_total_findings=0.0,
        min_total_findings=0,
        max_total_findings=0,
        mean_findings_per_screen=0.0,
        min_findings_per_screen=0.0,
        max_findings_per_screen=0.0,
        mean_planted_hits=mean_hits,
        min_planted_hits=min(hits),
        max_planted_hits=max(hits),
        mean_planted_recall_pct=0.0,
        min_planted_recall_pct=0.0,
        max_planted_recall_pct=0.0,
        mean_kr_count=mean_kr,
        min_kr_count=int(min(krs)),
        max_kr_count=int(max(krs)),
        mean_unscored=0.0,
        min_unscored=0,
        max_unscored=0,
        mean_planted_by_severity={},
        min_planted_by_severity={},
        max_planted_by_severity={},
    )


def format_decision(result: DecisionResult) -> str:
    lines = [
        f"## decision: {result.decision}",
        (
            f"recall margin: {result.recall_margin} "
            f"(candidate min − current max; must be > 0)"
            + (" — pass" if result.recall_pass else " — fail")
        ),
        (
            f"kr margin: {_fmt1(result.kr_margin)} "
            f"(current mean − candidate mean; must be ≥ 0)"
            + (" — pass" if result.kr_pass else " — fail")
        ),
    ]
    if result.decision == "KEEP":
        if len(result.failed_gates) == 2:
            lines.append("failed gates: recall, kr")
        else:
            lines.append(f"failed gate: {result.failed_gates[0]}")
    lines.append(GATE_WHY)
    return "\n".join(lines)
