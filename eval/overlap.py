"""Bounding-box overlap: intersection over the smaller box's area."""

from __future__ import annotations

from typing import Optional, Sequence

BBox = Sequence[float]  # [x, y, width, height]


def _area(bbox: BBox) -> float:
    return float(bbox[2]) * float(bbox[3])


def intersection_area(a: BBox, b: BBox) -> float:
    ax, ay, aw, ah = map(float, a)
    bx, by, bw, bh = map(float, b)
    ax2, ay2 = ax + aw, ay + ah
    bx2, by2 = bx + bw, by + bh
    ix1, iy1 = max(ax, bx), max(ay, by)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    return iw * ih


def overlap_ratio(a: Optional[BBox], b: Optional[BBox]) -> float:
    """Return intersection / min(area_a, area_b), or 0 if either box is missing/empty."""
    if a is None or b is None:
        return 0.0
    if len(a) != 4 or len(b) != 4:
        return 0.0
    area_a, area_b = _area(a), _area(b)
    if area_a <= 0 or area_b <= 0:
        return 0.0
    inter = intersection_area(a, b)
    if inter <= 0:
        return 0.0
    return inter / min(area_a, area_b)
