# Eval design: current vs candidate

_Design notes written during the build. Some reasoning here was revised later; `README.md` and `REPORT.md` are current._

## Goal
Compare two run folders: **current** (the prompt in use) and **candidate** (the proposed replacement). Print one answer: **SWITCH** (use candidate) or **KEEP** (keep current).

Example: today `current=runs/a`, `candidate=runs/b`. Next week `current=runs/a`, `candidate=runs/c`.

**Persona framing (lead the report with this):** The designer is the taste we are trying to capture — not someone who reviews every finding. The user and their coding agent (the host) see the findings and act on them. Wrong findings matter because the host may build them, and because a persona that flags what its designer already rejected is no longer that designer’s taste. We can only score “wrong” when a finding matches a known rejection. Extra findings that are not planted and not KR are **unscored**: we cannot vouch that they match the persona.

## Metrics
Only these three. Show each per run, then mean and min–max over 5 runs.

| Metric | What it is |
|---|---|
| Planted recall | Unique planted issues caught ÷ total in `planted.json`. Also split by P0 / P1 / hygiene (counts come from the file). |
| Total findings | How many findings the run produced (instructions to the host). |
| Known-rejection (KR) count | How many findings match a known rejection (known breaks with the designer’s taste). |

Whole numbers for counts. One decimal for means and percents.

**Total findings** is context, not cost. Always show mean findings per run and per screen, plus candidate − current. More findings is fine if they are good; what we can prove is limited. Use the count to show how much of the candidate’s output we cannot vouch for (not planted, not KR). Do not use it in SWITCH / KEEP.

## Planted match
Credit a finding only if all three are true:

1. Same screen.
2. Boxes overlap by **≥ 0.50 of the smaller box** (`intersection / min(area)`). Critic boxes are often too big; plain IoU is too harsh. 0.50 = at least half the smaller box overlaps.
3. Text match on `element` only (ignore case). Strip trailing `...` / `…` on both sides. Count a hit if the planted quoted label appears in the finding element, or if one string is a **prefix** of the other (**min 4 chars** on the prefix side — handles truncated labels like `"Partiall..."` ↔ `"Partially paid"`). Most planted issues have quotes. Exception: `s07-p2` (“the close (×) button”) — match `close` or `×`. Add `problem` later only if hand-check misses real hits.

One finding → one planted issue. If several issues pass, prefer a label that matches a **quoted string in the finding element** (so `"Failed"` beats unquoted `api-gateway`), then the **longer matching label**, then higher overlap. Also count a text hit if the finding element contains the **first two words** of the planted label in order (e.g. “Delivery fee helper note” ↔ `"Delivery fee is charged…"`). One planted issue → one credit per run.

**Known limit (mention in README):** the matcher checks that a finding points at the right *element*, not that it complains about the right *problem*. Example: s18 planted issue is the minus button being too small to tap; a finding on that same button about “no way to remove an item” can still get credit. This did not change scores when another finding in the run already caught the real issue.

## Known-rejection match
- Search text in `element` + `problem` + `fix` only (no bbox on KRs).
- Each KR has **3–6 phrases**. Prefer multi-word phrases. **One** hit = match. When several KRs match, prefer an `element` hit and the longer phrase.
- **kr-12 (empty space):** only if the *element* is mainly empty/blank space, and the problem is not really pagination / load-more.
- **Icon-convention KRs** (hamburger, overflow, share, heart, cart, avatars, search): also require label/clarity language — not a passing mention in a spacing or hit-target finding.
- Honor screen limits (`kr-10` only on `s01`).
- Planted + KR on the same finding → count as **planted only**. A real issue is not a false positive.
- **Calibrate on A run 1:** report (1) designer-rejected ÷ KR flags, and (2) KR-quoted rejects caught ÷ 14.

## Decision rule
Always print **SWITCH** or **KEEP**. No ties.

**SWITCH** only if both are true:

1. `min(candidate planted recall) > max(current planted recall)` — candidate’s worst run beats current’s best.
2. `mean(candidate KR count) ≤ mean(current KR count)` — candidate is not worse on known false positives, on average.

Else **KEEP**. Print both margins as numbers. Sign rule: **positive always means the candidate did better** (e.g. higher planted recall margin, lower KR margin as a positive “fewer known rejects”).

**Why the two gates differ:** A false SWITCH is costly, so recall is strict (worst candidate vs best current). A false KEEP is cheap, so KR only compares means. A slightly better candidate can still get KEEP. That is intentional.

## Matcher check (once, during build)
On **s01** (desktop), **s07** (mobile + unquoted close), and **s11** (big boxes), using current run 1 and candidate run 1:

1. Check every match the tool made (planted and KR). Count how many are correct.  
2. Also scan findings the tool did **not** match. Count real hits it missed.

Report both, e.g. **14/15 matches correct, 1 missed**. Need **≥ 90%** of made matches correct **and ≥ 90%** of real hits caught. If either fails, fix and check again. Save the checked cases (hits, false matches, and misses) as tests.

A matcher that returns no matches must not “pass” by default — misses are part of the check.

## Build order
1. Overlap helper + planted matcher  
2. KR phrases + matcher (planted wins on conflict)  
3. Per-run metrics + mean / min–max  
4. SWITCH / KEEP + margins (`--current`, `--candidate`)  
5. CLI table + JSON (lead with persona framing; always include findings context)  
6. Hand-check → freeze golden tests  

## Tests
- Planted: clear hit; overlap &lt; 0.50 → no credit; two findings on one issue → one credit.  
- KR: `kr-10` only on `s01`; planted + KR → planted only.  
- Decision: one SWITCH fixture; one KEEP fixture; candidate worst recall = current best recall → KEEP.  
- Goldens from the three-screen hand-check (including known misses).

## Run shape
```bash
python -m eval compare --current runs/a --candidate runs/b --labels labels
```

## Known limits (for README)
- **Element ≠ problem** — planted match checks the control, not whether the complaint is the planted failure mode (see s18 minus-button example above). Hand-check on s01/s07/s11 × A1/B1: **13/14** matches correct, **13/14** real hits caught. Known miss left frozen: `b1-s11-8` (hand `s11-p2`, matcher `s11-p1` via quote/length tie-break on a both-cards bbox). See `notes/planted_handcheck.md`.  
- **s10-p2 known miss** — `a1-s10-1` / `b1-s10-1` match the text, but the critic box is one row too high (overlap ~0.02). Overlap threshold stays 0.50.  
- **KR phrases are keyword-based** — they can flag findings that only mention a rejected pattern in passing. Tuned on A/B runs 1–4 (held-out run 5); still imperfect. Messy labels: designer *confirmed* `a1-s01-6` and `a1-s17-5` even though they look like known rejections — written rules still win for the tool.  
- **KR matcher frozen.** No more phrase changes. Held-out run 5: **39/39** flags right by the written rules, with **3 borderline** (`a5-s04-5`, `b5-s12-9`, `b5-s17-6` — mostly size complaints that also mention a label) and **1 known miss** (`b5-s17-3`, plain colour-block product images). Report can say **39/39 with 3 borderline**.

## Another week (for README)
- **Local model as KR judge** — replace keyword KR matching with a small local model (no API key, no cost, still offline). Check it against the designer’s A run 1 verdicts and run it a few times for stability. Not doing it now: it means installing a model just to run the tool, and there are only 14 labeled KR-quoted rejects to evaluate against.

## Considered and rejected
- **Weighted recall** — weights are guesswork; raw P0 / P1 / hygiene counts are enough.  
- **Planted hits per 100 findings** — same info as recall + total findings.  
- **Extra planted ÷ extra KR** — blows up when KR delta ≈ 0; the decision rule already uses both.  
- **Stability as its own metric** — min–max already shows spread.  
- **Copy current run 1 designer verdicts onto the candidate** — only ~half of candidate findings match well; cannot decide SWITCH / KEEP.  
- **Reuse current’s leftover confirm/reject rate on the candidate** — the candidate’s mix is different.  
- **Best/worst bounds on unlabeled findings** — for a louder candidate, best always wins and worst always loses.  
- **Current run 1 real reject rate vs KR count** — needs designer labels, which will not exist for prompt C; not a tool metric. Mention in the report instead.  
- **Compare only the candidate’s top 6 to current** — cut to keep things simple; it would not change SWITCH / KEEP.  
- **Treat total findings as designer review cost** — the designer is the persona, not the reviewer; the host acts on findings. Wrong findings (KR) are the scored harm; raw volume is unscored context only.
