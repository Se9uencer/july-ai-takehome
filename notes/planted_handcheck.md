# Planted matcher hand-check (s01, s07, s11 × A/B run 1)

Checked every finding against `planted.json` **descriptions** (not taste). Matcher only uses element + bbox; right element / wrong problem would be **element-not-problem** (known limit, not a matcher bug). None of those showed up here.

## Score
- **13/14** matches the matcher made are correct (≥ 90%)
- **13/14** real hits caught (≥ 90%)

## Wrong (not fixed)
| Finding | Hand | Matcher | Why |
|---|---|---|---|
| `b1-s11-8` | `s11-p2` | `s11-p1` | Element names both cards; problem is corner radii on Pro plan (`s11-p2`). Longer-label tie-break prefers `"Payment method"` → `s11-p1`. Thresholds already pass; leaving longer-label alone. |

## Findings

### A run 1 — s01
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| a1-s01-1 | none | none | Chart pale bars |
| a1-s01-2 | s01-p2 | s01-p2 | Outstanding card offset |
| a1-s01-3 | none | none | Chart no axis |
| a1-s01-4 | s01-p3 | s01-p3 | Recent transactions heading |
| a1-s01-5 | none | none | Table headers |
| a1-s01-6 | none | none | Empty area |

### A run 1 — s07
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| a1-s07-1 | s07-p1 | s07-p1 | Get started contrast |
| a1-s07-2 | none | none | Hero gradient |
| a1-s07-3 | none | none | Account link |
| a1-s07-4 | none | none | Page dots |
| a1-s07-5 | s07-p2 | s07-p2 | Close tap target |
| a1-s07-6 | none | none | Empty gaps |

### A run 1 — s11
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| a1-s11-1 | s11-p3 | s11-p3 | Update card pill |
| a1-s11-2 | none | none | Cancel subscription |
| a1-s11-3 | s11-p1 | s11-p1 | Heading hierarchy |
| a1-s11-4 | none | none | Download links |
| a1-s11-5 | none | none | Header contrast |
| a1-s11-6 | none | none | Empty area |

### B run 1 — s01
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| b1-s01-1 | none | none | Chart pale bars |
| b1-s01-2 | none | none | Chart no axis |
| b1-s01-3 | s01-p2 | s01-p2 | Outstanding offset |
| b1-s01-4 | s01-p3 | s01-p3 | Recent transactions heading |
| b1-s01-5 | none | none | Table |
| b1-s01-6 | none | none | Delta colour |
| b1-s01-7 | none | none | Empty lower half |
| b1-s01-8 | none | none | Last 12 months |
| b1-s01-9 | s01-p1 | s01-p1 | Export competing primary |
| b1-s01-10 | none | none | Sidebar |

### B run 1 — s07
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| b1-s07-1 | s07-p1 | s07-p1 | Get started contrast |
| b1-s07-2 | none | none | Hero |
| b1-s07-3 | s07-p2 | s07-p2 | Close tap target |
| b1-s07-4 | none | none | Account link |
| b1-s07-5 | none | none | Pagination dots |
| b1-s07-6 | none | none | Subtitle contrast |
| b1-s07-7 | none | none | Empty gap |
| b1-s07-8 | none | none | Dots alignment |
| b1-s07-9 | none | none | Lisbon caption |

### B run 1 — s11
| Finding | Hand | Matcher | Notes |
|---|---|---|---|
| b1-s11-1 | none | none | Cancel subscription |
| b1-s11-2 | s11-p3 | s11-p3 | Update card pill |
| b1-s11-3 | s11-p1 | s11-p1 | Heading hierarchy |
| b1-s11-4 | none | none | Download links |
| b1-s11-5 | none | none | Billing header |
| b1-s11-6 | none | none | Card icon |
| b1-s11-7 | none | none | Secondary text |
| b1-s11-8 | s11-p2 | **s11-p1** | Known mismatch (see above) |
| b1-s11-9 | none | none | Page layout |
