"""Match critique findings to planted issues."""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Optional, Sequence

from eval.overlap import overlap_ratio

OVERLAP_THRESHOLD = 0.50
MIN_PREFIX_LEN = 4

# Planted issues with no quoted label in `element`.
_UNQUOTED_ELEMENT_TOKENS = {
    # Design: match on "close" or "×" only (no bare "x" — too many false hits).
    "s07-p2": ("close", "×"),
}

_QUOTE_RE = re.compile(r'["“”](.+?)["“”]')
_WORD_RE = re.compile(r"\S+")


def quoted_labels(element: str) -> list[str]:
    """Extract quoted substrings from an element string."""
    return _QUOTE_RE.findall(element or "")


def strip_trailing_ellipsis(text: str) -> str:
    """Remove trailing '...' or '…' (and repeats) for truncation-safe compares."""
    s = (text or "").strip()
    while True:
        if s.endswith("..."):
            s = s[:-3].rstrip()
        elif s.endswith("…"):
            s = s[:-1].rstrip()
        else:
            break
    return s


def text_compatible(a: str, b: str, *, min_len: int = MIN_PREFIX_LEN) -> bool:
    """
    True if stripped strings are equal or one is a prefix of the other.

    Requires the prefix side to be at least min_len characters so short
    fragments do not match everything.
    """
    a_n = strip_trailing_ellipsis(a).lower()
    b_n = strip_trailing_ellipsis(b).lower()
    if not a_n or not b_n:
        return False
    if a_n == b_n:
        return True
    if len(a_n) >= min_len and b_n.startswith(a_n):
        return True
    if len(b_n) >= min_len and a_n.startswith(b_n):
        return True
    return False


def first_two_words(label: str) -> Optional[str]:
    """First two whitespace-separated tokens of a label, or None."""
    words = _WORD_RE.findall(strip_trailing_ellipsis(label))
    if len(words) < 2:
        return None
    return f"{words[0]} {words[1]}"


def _pair_match_length(label: str, other: str) -> int:
    """
    Specificity score for one planted label vs one finding string.

    Allows short labels (e.g. "$20") when they prefix/appear in a longer
    finding quote; score is the longer side so "$20 / month" beats "Pro".
    """
    a = strip_trailing_ellipsis(label).lower()
    b = strip_trailing_ellipsis(other).lower()
    if not a or not b:
        return 0
    if a == b or b.startswith(a) or a.startswith(b) or a in b or b in a:
        return max(len(a), len(b))
    return 0


def label_match_detail(label: str, finding_element: str) -> tuple[bool, int]:
    """
    Match one planted label to a finding element.

    Returns (quoted_in_finding, match_length). quoted_in_finding is True when
    the label matches a quoted string in the finding element (preferred in
    tie-breaks over unquoted substring hits like api-gateway vs "Failed").
    """
    finding = finding_element or ""
    finding_norm = strip_trailing_ellipsis(finding).lower()
    norm_label = strip_trailing_ellipsis(label).lower()
    if not norm_label:
        return False, 0

    quoted_hit = False
    best = 0

    for quote in quoted_labels(finding):
        length = _pair_match_length(label, quote)
        if length > 0:
            quoted_hit = True
            best = max(best, length)

    if norm_label in finding_norm:
        best = max(best, len(norm_label))
    if text_compatible(label, finding):
        best = max(best, len(norm_label))

    # Two-word prefix: finding contains the first two words of the planted label.
    two = first_two_words(label)
    if two and two.lower() in finding_norm:
        best = max(best, len(two))

    return quoted_hit, best


def match_length_for_label(label: str, finding_element: str) -> int:
    """How specific a planted label match is against the finding element."""
    return label_match_detail(label, finding_element)[1]


def best_match_detail(
    finding_element: str, planted_issue: Mapping[str, Any]
) -> tuple[bool, int]:
    """
    Best (quoted_in_finding, match_length) for this finding vs one planted issue.
    """
    finding = finding_element or ""
    finding_lower = finding.lower()
    issue_id = planted_issue.get("issue_id", "")
    if issue_id in _UNQUOTED_ELEMENT_TOKENS:
        best = 0
        for tok in _UNQUOTED_ELEMENT_TOKENS[issue_id]:
            if tok.lower() in finding_lower:
                best = max(best, len(tok))
        return False, best

    labels = quoted_labels(planted_issue.get("element") or "")
    if not labels:
        return False, 0

    best_quoted = False
    best_len = 0
    for label in labels:
        quoted, length = label_match_detail(label, finding)
        if length <= 0:
            continue
        key = (1 if quoted else 0, length)
        best_key = (1 if best_quoted else 0, best_len)
        if key > best_key:
            best_quoted = quoted
            best_len = length
    return best_quoted, best_len


def best_match_length(finding_element: str, planted_issue: Mapping[str, Any]) -> int:
    """Longest match-length score for this finding against one planted issue."""
    return best_match_detail(finding_element, planted_issue)[1]


def element_text_matches(
    finding_element: str,
    planted_issue: Mapping[str, Any],
) -> bool:
    """True if the finding element text satisfies the planted text rule."""
    return best_match_length(finding_element, planted_issue) > 0


def match_finding_to_planted(
    finding: Mapping[str, Any],
    screen: str,
    planted_issues: Sequence[Mapping[str, Any]],
    *,
    overlap_threshold: float = OVERLAP_THRESHOLD,
) -> Optional[tuple[str, float]]:
    """
    Return (issue_id, overlap) for the best planted match on this screen, or None.

    A match requires overlap >= threshold and a text hit on element. When more
    than one issue qualifies, prefer: (1) label that matches a quoted string in
    the finding element, (2) longer matching label, (3) higher overlap.
    """
    bbox = finding.get("bbox")
    element = finding.get("element") or ""
    best_id: Optional[str] = None
    best_key: Optional[tuple[int, int, float]] = None

    for issue in planted_issues:
        quoted, match_len = best_match_detail(element, issue)
        if match_len <= 0:
            continue
        ov = overlap_ratio(bbox, issue.get("bbox"))
        if ov < overlap_threshold:
            continue
        key = (1 if quoted else 0, match_len, ov)
        if best_key is None or key > best_key:
            best_key = key
            best_id = issue["issue_id"]

    if best_id is None or best_key is None:
        return None
    return best_id, best_key[2]


def planted_hits_for_run(
    findings: Iterable[Mapping[str, Any]],
    planted: Mapping[str, Any],
    *,
    overlap_threshold: float = OVERLAP_THRESHOLD,
) -> set[str]:
    """
    Unique planted issue_ids credited for one run.

    Each finding maps to at most one issue (quoted-label hit, then longer
    matching label, then highest overlap). Each issue is credited at most
    once even if several findings hit it.

    Each finding must include `_screen` or `screen` naming the screen id (e.g. s01).
    """
    hits: set[str] = set()
    for finding in findings:
        screen = finding.get("_screen") or finding.get("screen")
        if not screen:
            continue
        screen_data = planted.get(screen) or {}
        issues = screen_data.get("issues") or []
        matched = match_finding_to_planted(
            finding,
            screen,
            issues,
            overlap_threshold=overlap_threshold,
        )
        if matched:
            hits.add(matched[0])
    return hits
