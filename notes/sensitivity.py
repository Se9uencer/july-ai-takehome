"""One-off sensitivity check for planted recall (not part of the tool).

The tool's matcher is strict, so its recall is a floor. This recounts planted
hits with looser, fixed rules to see whether the A vs B recall result changes.

Rules (fixed before looking at the result):
  1. Tool matcher: same as `python3 -m eval compare`.
  2. Looser text: a planted issue counts as caught if ANY finding on that
     screen passes the tool's text rule OR contains the first two words of a
     quoted planted label, AND overlaps it by >= 0.50 of the smaller box.
     A finding may credit more than one planted issue (no tie-break).
  3. Looser text, ignore boxes: same as 2 with no overlap check.

Run from the repo root:  python3 notes/sensitivity.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval import planted as P  # noqa: E402


def _words(s: str) -> list[str]:
    return P.strip_trailing_ellipsis(s).lower().replace('"', "").split()


def _loose_text(element: str, issue: dict) -> bool:
    if P.best_match_length(element, issue) > 0:
        return True
    ew = _words(element)
    for label in P.quoted_labels(issue["element"]):
        lw = _words(label)
        if len(lw) >= 2 and any(ew[k : k + 2] == lw[:2] for k in range(len(ew))):
            return True
    return False


def _load(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    return data["findings"] if isinstance(data, dict) else data


def hits_per_run(prompt_dir: Path, planted: dict, rule: str) -> list[int]:
    out = []
    for run in sorted(p for p in prompt_dir.iterdir() if p.name.startswith("run_")):
        hits: set[str] = set()
        for f in sorted(run.glob("s*.json")):
            screen = f.stem
            issues = planted[screen]["issues"]
            for fd in _load(f):
                if rule == "tool":
                    m = P.match_finding_to_planted(fd, screen, issues)
                    if m:
                        hits.add(m[0])
                    continue
                for issue in issues:
                    if not _loose_text(fd.get("element") or "", issue):
                        continue
                    if rule == "loose" and P.overlap_ratio(fd.get("bbox"), issue["bbox"]) < 0.5:
                        continue
                    hits.add(issue["issue_id"])
        out.append(len(hits))
    return out


def main() -> None:
    planted = json.loads((ROOT / "labels/planted.json").read_text())
    rules = [("tool", "Tool matcher"), ("loose", "Looser text"), ("nobox", "Looser text, ignore boxes")]
    print(f"{'rule':<28}{'A runs':<24}{'A mean':>7}  {'B runs':<24}{'B mean':>7}  B worst - A best")
    for key, name in rules:
        a = hits_per_run(ROOT / "runs/a", planted, key)
        b = hits_per_run(ROOT / "runs/b", planted, key)
        print(f"{name:<28}{str(a):<24}{sum(a)/len(a):>7.1f}  {str(b):<24}{sum(b)/len(b):>7.1f}  {min(b) - max(a):>+d}")


if __name__ == "__main__":
    main()
