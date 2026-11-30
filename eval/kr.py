"""Match critique findings to known rejections."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Optional, Sequence, Union

from eval.planted import match_finding_to_planted

# 3–6 phrases per KR. Prefer multi-word. One hit = match.
# Tuned on A/B runs 1–4 review; held-out check on run 5.
KR_PHRASES: dict[str, tuple[str, ...]] = {
    "kr-01": (
        "hamburger menu",
        "hamburger icon",
        "hamburger and",
        "the hamburger",
        "unlabelled hamburger",
        "unlabeled hamburger",
    ),
    "kr-02": (
        "kebab menu",
        "kebab button",
        "kebab buttons",
        "overflow menu",
        "overflow button",
        "three-dot overflow",
        "three-dot menu",
        "three-dot icons",
        "three-dot row",
        "vertical-dots",
        "vertical dots",
        "⋮",
    ),
    "kr-03": (
        "share icon",
        "share button",
        "box with upward arrow",
        "box with an arrow",
    ),
    "kr-04": (
        "heart (save)",
        "icon-only heart",
        "heart button",
        "heart icon",
        "heart saves",
    ),
    "kr-05": (
        "cart icon",
        "shopping cart",
        "header cart",
        "cart in the header",
    ),
    "kr-06": (
        "pagination dots",
        "page indicator",
        "carousel dots",
        "page dots",
        "inactive dots",
    ),
    "kr-07": (
        "formatting toolbar",
        "toolbar icons",
        "formatting controls",
        "formatting toolbar icons",
        "writers know these icons",
    ),
    "kr-08": (
        "collaborator avatar",
        "avatar circles",
        "avatar chips",
        "avatars \"mr\"",
        "avatars 'mr'",
        "avatar chips \"mr\"",
        "mr/jr avatars",
        "avatars in an editor",
        "who's here",
        "initials circles",
        "two initials",
    ),
    "kr-09": (
        "bottom nav",
        "bottom navigation",
        "bottom tab bar",
        "inactive bottom",
        "bottom tab",
        "inactive tab",
    ),
    "kr-10": (
        "pale blue",
        "jan–nov bars",
        "jan-nov bars",
        "nearly vanishes",
        "historical bars",
        "only the current month",
    ),
    "kr-11": (
        "flat color blocks",
        "flat colour blocks",
        "flat color placeholders",
        "flat colour placeholders",
        "flat gradient with no",
        "empty gradient with no",
        "color thumbnails",
        "colour thumbnails",
        "flat pastel",
        "colour placeholders",
        "flat colour placeholders",
    ),
    # kr-12 uses matches_kr12(), not KR_PHRASES alone.
    "kr-12": (),
    "kr-13": (
        "small uppercase",
        "small gray uppercase",
        "small grey uppercase",
        "tiny gray uppercase",
        "tiny grey uppercase",
        "uppercase table",
        "uppercase header",
        "tiny, uppercase",
        "uppercase, grey",
        "uppercase labels are very small",
    ),
    "kr-14": (
        "magnifying glass",
        "magnifying-glass",
        "search field icon",
        "search icon are",
        "search icon is",
        "placeholder text and the search icon",
    ),
}

_KR12_ELEMENT_STARTS = (
    "empty space",
    "empty area",
    "empty gap",
    "empty lower",
    "blank area",
    "blank band",
    "blank gap",
    "unused strip",
    "unused gap",
    "large unused",
)

# In-card / in-row empty space is NOT kr-12 (designer confirmed those).
_KR12_EXCLUDE_SUBJECT = (
    "in the card",
    "in the line items",
    "between them",
    "between label and",
    "between the label",
    "600px of empty",
)

_KR12_EXCLUDE_PAGINATION_PRIMARY = (
    "no pagination",
    "load-more",
    "load more",
    "row count",
    "showing 1-",
)

# Page-level empty (bottom / right / above footer), even with another ask.
_KR12_PAGE_LEVEL = (
    "bottom of the page",
    "bottom of the screen",
    "bottom of the viewport",
    "leaving the bottom",
    "lower 40%",
    "bottom 40%",
    "unused strip on the right",
    "empty area on the right",
    "large empty area on the right",
    "empty area below",
    "empty space below",
    "empty space sits below",
    "large blank area",
    "large empty area below",
    "large empty region",
    "empty space above the footer",
    "empty space above the sticky",
    "empty space above the bottom",
    "empty space above the pinned",
    "above the footer buttons",
    "above the sticky",
    "above the pinned",
    "spacing between the pagination",
    "spacing between pagination",
    "spacing between page dots",
    "vertical spacing between",
    "empty space between pagination",
    "empty gap separates",
    "large unused gap separates",
    "large empty gap separates",
    "large blank gap",
)

# kr-06: dots themselves (size/pale/unclear/alignment), not empty-gap findings.
_KR06_DOT_COMPLAINT = (
    "tiny",
    "pale",
    "small",
    "low contrast",
    "barely visible",
    "hard to see",
    "hard to tell",
    "invisible",
    "enlarge",
    "darken",
    "left-aligned",
    "alignment",
    "align",
)

_KR06_EMPTY_GAP_NOT_DOTS = (
    "empty gap",
    "empty space between",
    "large unused gap",
    "vertical spacing between",
    "spacing between the pagination",
    "spacing between page dots",
    "spacing between pagination",
    "unbalanced",
    "rebalance",
)

# kr-09: inactive bottom-tab contrast — not duplicate cart mentions.
_KR09_INACTIVE = (
    "inactive tab",
    "inactive tabs",
    "inactive bottom",
    "inactive labels",
    "inactive nav",
    "light grey",
    "light gray",
    "pale grey",
    "pale gray",
    "low contrast",
    "low in contrast",
)

_ICON_LABEL_KRS = {
    "kr-01",
    "kr-02",
    "kr-03",
    "kr-04",
    "kr-05",
    "kr-08",
    "kr-14",
}
_ICON_LABEL_INTENT = (
    "no label",
    "no labels",
    "or label",
    "unlabelled",
    "unlabeled",
    "without a label",
    "add a label",
    "add an accessible label",
    "accessible label",
    "with a label",
    "unclear",
    "tooltip",
    "no hint",
    "ambiguous",
    "explain",
    "explained",
    "unexplained",
    "what it does",
    "what actions",
    "what each",
    "what they",
    "indicating",
    "contents are not",
    "no indication",
)

ScreensSpec = Union[str, Sequence[str]]

# Written KR rules override these A run 1 confirms when tuning (messy labels).
MESSY_KR_LABEL_FINDINGS = (
    "a1-s01-6",
    "a1-s17-5",
)


def finding_search_text(finding: Mapping[str, Any]) -> str:
    """Lowercased element + problem + fix."""
    parts = [
        finding.get("element") or "",
        finding.get("problem") or "",
        finding.get("fix") or "",
    ]
    return " ".join(parts).lower()


def finding_subject_text(finding: Mapping[str, Any]) -> str:
    """Element + problem only (phrases must not match from fix alone)."""
    return f"{finding.get('element') or ''} {finding.get('problem') or ''}".lower()


def screen_allowed(screens: ScreensSpec, screen: str) -> bool:
    if screens == "any":
        return True
    if isinstance(screens, str):
        return screen == screens
    return screen in screens


def load_kr_meta(known_rejections: Sequence[Mapping[str, Any]]) -> dict[str, ScreensSpec]:
    return {kr["rejection_id"]: kr["screens"] for kr in known_rejections}


def _element_mainly_empty_space(element: str) -> bool:
    el = (element or "").lower().strip()
    for prefix in ("a large ", "large ", "a "):
        if el.startswith(prefix):
            el = el[len(prefix) :].lstrip()
            break
    return any(el.startswith(start) for start in _KR12_ELEMENT_STARTS)


def matches_kr12(finding: Mapping[str, Any]) -> bool:
    """
    Page-level empty space (bottom / right / above footer), per known_rejections.

    Not in-card or in-row gutters. Pagination-as-primary findings excluded.
    """
    element = (finding.get("element") or "").lower()
    problem = (finding.get("problem") or "").lower()
    subject = f"{element} {problem}"

    if any(ex in subject for ex in _KR12_EXCLUDE_SUBJECT):
        return False
    if any(ex in subject for ex in _KR12_EXCLUDE_PAGINATION_PRIMARY):
        # Still allow "empty space between pagination dots and CTA" (gap, not missing pagination).
        if "no pagination" in subject or "load-more" in subject or "load more" in subject:
            return False
        if "row count" in subject or "showing 1-" in subject:
            return False

    if _element_mainly_empty_space(finding.get("element") or ""):
        return True

    if any(p in subject for p in _KR12_PAGE_LEVEL):
        return True

    return False


def matches_kr06(finding: Mapping[str, Any], subject: str) -> bool:
    """Dots too small/pale/unclear/misaligned — not empty-gap findings that only mention dots."""
    if not any(p in subject for p in KR_PHRASES["kr-06"]):
        return False
    # Empty-gap findings that mention dots belong to kr-12.
    if any(p in subject for p in _KR06_EMPTY_GAP_NOT_DOTS) and matches_kr12(finding):
        return False
    if any(p in subject for p in _KR06_EMPTY_GAP_NOT_DOTS) and not any(
        c in subject for c in _KR06_DOT_COMPLAINT
    ):
        return False
    # Require a real complaint about the dots (incl. alignment).
    return any(c in subject for c in _KR06_DOT_COMPLAINT)


def matches_kr09(finding: Mapping[str, Any], subject: str) -> bool:
    """Inactive bottom-tab contrast — not settings tabs or duplicate cart."""
    bottom = (
        "bottom nav",
        "bottom navigation",
        "bottom tab",
        "bottom tab bar",
        "inactive bottom",
    )
    if not any(p in subject for p in bottom):
        return False
    return any(p in subject for p in _KR09_INACTIVE)


def matches_kr14(finding: Mapping[str, Any], subject: str) -> bool:
    """Magnifying glass in a search field — not a sidebar search icon next to hamburger."""
    if "hamburger" in subject:
        return False
    if "sidebar" in subject and "search field" not in subject and "search input" not in subject:
        return False
    return any(p in subject for p in KR_PHRASES["kr-14"])


def match_finding_to_kr(
    finding: Mapping[str, Any],
    screen: str,
    *,
    kr_screens: Optional[Mapping[str, ScreensSpec]] = None,
) -> Optional[str]:
    """
    Return the best matching known-rejection id, or None.

    Phrases match on element+problem only (not fix alone). When several KRs
    match, prefer an element hit and the longer phrase.
    """
    element = (finding.get("element") or "").lower()
    subject = finding_subject_text(finding)
    candidates: list[tuple[int, int, str]] = []

    for kr_id, phrases in KR_PHRASES.items():
        screens: ScreensSpec
        if kr_screens is not None and kr_id in kr_screens:
            screens = kr_screens[kr_id]
        elif kr_id == "kr-10":
            screens = ["s01"]
        else:
            screens = "any"
        if not screen_allowed(screens, screen):
            continue

        if kr_id == "kr-12":
            if matches_kr12(finding):
                candidates.append((1, 20, kr_id))
            continue

        if kr_id == "kr-06":
            if matches_kr06(finding, subject):
                # Prefer element mention of dots.
                in_el = 1 if any(p in element for p in phrases) else 0
                candidates.append((in_el, 12, kr_id))
            continue

        if kr_id == "kr-09":
            if matches_kr09(finding, subject):
                in_el = 1 if any(p in element for p in phrases) else 0
                candidates.append((in_el, 12, kr_id))
            continue

        if kr_id == "kr-14":
            if matches_kr14(finding, subject):
                in_el = 1 if any(p in element for p in phrases) else 0
                candidates.append((in_el, len("search icon"), kr_id))
            continue

        # Share/cart/hamburger must be named in the element (not a passing mention).
        if kr_id in {"kr-01", "kr-03", "kr-05"} and not any(
            p in element for p in phrases
        ):
            continue

        best_local: Optional[tuple[int, int]] = None
        for phrase in phrases:
            if phrase in element:
                score = (1, len(phrase))
            elif phrase in subject:
                score = (0, len(phrase))
            else:
                continue
            if best_local is None or score > best_local:
                best_local = score
        if best_local is None:
            continue
        if kr_id in _ICON_LABEL_KRS and not any(
            intent in subject for intent in _ICON_LABEL_INTENT
        ):
            continue
        candidates.append((best_local[0], best_local[1], kr_id))

    if not candidates:
        return None
    candidates.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return candidates[0][2]


def classify_finding(
    finding: Mapping[str, Any],
    screen: str,
    planted_issues: Sequence[Mapping[str, Any]],
    *,
    kr_screens: Optional[Mapping[str, ScreensSpec]] = None,
) -> tuple[str, Optional[str]]:
    planted = match_finding_to_planted(finding, screen, planted_issues)
    if planted is not None:
        return "planted", planted[0]
    kr_id = match_finding_to_kr(finding, screen, kr_screens=kr_screens)
    if kr_id is not None:
        return "kr", kr_id
    return "neither", None


def kr_hits_for_run(
    findings: Iterable[Mapping[str, Any]],
    planted: Mapping[str, Any],
    *,
    known_rejections: Optional[Sequence[Mapping[str, Any]]] = None,
) -> list[str]:
    kr_screens = load_kr_meta(known_rejections) if known_rejections is not None else None
    hit_ids: list[str] = []
    for finding in findings:
        screen = finding.get("_screen") or finding.get("screen")
        if not screen:
            continue
        issues = (planted.get(screen) or {}).get("issues") or []
        bucket, _ = classify_finding(
            finding,
            screen,
            issues,
            kr_screens=kr_screens,
        )
        if bucket == "kr":
            hit_ids.append(finding.get("finding_id") or "")
    return hit_ids


def is_kr_quoted_reject_note(note: Optional[str]) -> bool:
    if not note:
        return False
    return note.strip() != "Not an issue on this screen."


def calibrate_kr_against_reviews(
    findings: Sequence[Mapping[str, Any]],
    reviews: Mapping[str, Mapping[str, Any]],
    planted: Mapping[str, Any],
    known_rejections: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    kr_screens = load_kr_meta(known_rejections)
    kr_flags: list[str] = []
    kr_flags_rejected: list[str] = []
    quoted_reject_ids: list[str] = []
    quoted_caught: list[str] = []

    for finding in findings:
        fid = finding.get("finding_id") or ""
        screen = finding.get("_screen") or finding.get("screen")
        if not screen or fid not in reviews:
            continue
        review = reviews[fid]
        issues = (planted.get(screen) or {}).get("issues") or []
        bucket, _ = classify_finding(
            finding, screen, issues, kr_screens=kr_screens
        )

        if review.get("verdict") == "rejected" and is_kr_quoted_reject_note(
            review.get("note")
        ):
            quoted_reject_ids.append(fid)
            raw = match_finding_to_kr(finding, screen, kr_screens=kr_screens)
            if raw is not None:
                quoted_caught.append(fid)

        if bucket == "kr":
            kr_flags.append(fid)
            if review.get("verdict") == "rejected":
                kr_flags_rejected.append(fid)

    return {
        "kr_flags": kr_flags,
        "kr_flags_rejected_by_designer": kr_flags_rejected,
        "precision_num": len(kr_flags_rejected),
        "precision_den": len(kr_flags),
        "quoted_reject_ids": quoted_reject_ids,
        "quoted_caught": quoted_caught,
        "recall_num": len(quoted_caught),
        "recall_den": len(quoted_reject_ids),
        "messy_label_ids": [fid for fid in MESSY_KR_LABEL_FINDINGS if fid in reviews],
    }
