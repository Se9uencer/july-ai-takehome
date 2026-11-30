# Critique prompt eval

This tool answers the question from the original README file (now `TASK.md`): is the new version actually better, or does it just look different?

That is why the tool takes a current prompt (what is in use) and a candidate (the proposed replacement), not a side-by-side of two named prompts. Today it compares A vs B; next week it could be D vs F. It outputs SWITCH or KEEP.

My recommendation on A vs B is in `REPORT.md`.

## How to run it

Needs Python 3 and the standard library only. No installs.

```bash
python3 -m eval compare --current runs/a --candidate runs/b --labels labels
```

It prints a table for each run (planted recall split by P0 / P1 / hygiene, findings, known-rejection count, unscored findings), then means and min–max, then deltas, then SWITCH or KEEP with both margins.

To save the same numbers to a file:

```bash
python3 -m eval compare --current runs/a --candidate runs/b --labels labels --json out.json
```

To run the tests:

```bash
python3 -m unittest discover -s tests
```

For a new prompt C, keep `--current` on the prompt in use and point `--candidate` at `runs/c`.

## How it works

**Planted match.** A finding counts if it is on the same screen, its box overlaps the planted box by at least half of the smaller box, and the element text matches (quoted label, prefix, or the first two words of the planted label). If two planted issues both fit, a label that matches a quote in the finding wins first, then the longer label, then higher overlap. If a finding matches both planted and a known rejection, it counts as planted only.

**Known-rejection (KR) match.** Phrase hits from `labels/known_rejections.json` on element, problem, and fix (no box check). A few rules cover empty space and icon KRs. Tuned on A run 1.

**Decision.** SWITCH only if both are true: the candidate’s worst planted-recall run beats the current’s best, and the candidate’s mean KR count is less than or equal to the current’s. Otherwise KEEP. A positive margin means the candidate did better.

## Decisions I made (and why)

- The criteria to switch are intentionally strict. We only switch if the new prompt is legitimately better than the current one.
- Candidate's worst run has to beat Current's best run on recall, not on mean across all runs. With five runs, two fairly equal prompts would be a coin flip on the mean. A wrong SWITCH decision is more costly than keeping a slightly worse but already accepted prompt, so the candidate’s worst run has to beat the current’s best.
- KR only compares means. The recall gate already guards against a bad switch; KR just checks that the candidate isn't worse at breaking the designer's taste. A stricter KR test wouldn't make switching any safer, it would only block good candidates more often.
- Total findings are just context, they don't hurt or help a prompt's evaluation. In the product, nobody reviews each finding; they go straight to the user and their coding agent, who act on them. The designer is the taste the critic is meant to match, not a reviewer. So a longer list isn't bad by itself. What we can score as wrong is a finding that goes against that taste (a known rejection). Everything else that isn't planted stays unscored, because we can't vouch for it either way.
- The designer broke their own rules twice when reviewing prompt A run 1. When I evaluate, I favor their rules over their precedent of breaking them. Twice in A run 1 (`a1-s01-6`, `a1-s17-5`) the designer confirmed a finding their own rules say not to flag. I don't have the designer's judgement, so the tool follows the rules when the rules and reviews disagree.

More detail is in `notes/eval_design.md` (design notes written during the build). The evidence behind the known-rejection review is in `notes/kr_review/` (runs 1–4 used for tuning, run 5 held out), the planted hand-check is in `notes/planted_handcheck.md`, and the recall sensitivity check is `notes/sensitivity.py`.

## Decisions I rejected

- **Weighted recall** (for example P0 counts 3×, P1 2×, etc.). The weights would be guesses from my end.
- **Scoring planted hits per 100 findings.** Suggested by Cursor, but same information as recall plus total findings.
- **Extra planted hits ÷ extra KR.** Becomes hard to make use of when the two prompts have about the same KR count. The decision rule already looks at planted hits and KR separately, through the two gates, so there's no need to squash them into one volatile number.
- **Stability as its own metric.** The min–max range already shows how much runs vary.
- **Copying A run 1's designer verdicts onto B.** Only some of B's findings line up with an A finding, so most of B would stay unlabeled.
- **Reusing A's reject rate for B's unlabeled findings.** B's findings are a different mix (much more about icons and labels), so I couldn't confidently say A's rate carried over.
- **Best-case / worst-case bounds on unscored findings.** Suggested by Cursor: compare the prompts assuming every unscored finding is right (best case), then all wrong (worst case). The prompt with more findings always wins the first and loses the second. B has 116.6 unscored per run vs A's 60.0, so the bounds point opposite ways and decide nothing.
- **A run 1's real reject rate (31%) as a tool metric.** It needs designer verdicts, which won't exist for prompt C. It's in the report instead.
- **Comparing only B's top 6 findings to A**, since B's accuracy drops towards later findings (B's findings 7–10 hit a planted issue only 1–6% of the time). Cut to keep the tool simple.
- **Total findings as review cost and part of the evaluator.** The designer isn't the reviewer when this tool is actually used (see above).
- **Deciding SWITCH from mean recall.** With five runs, noise alone can flip which mean is higher.
- **An LLM judge inside the tool.** Its answers would vary from run to run, which is the same problem we're measuring. It would also need an API key and complicate the tool.

## What I'd do with another week

- **A local model as the KR judge.** The phrase matcher flags findings that only mention a rejected pattern in passing. A local model could judge intent instead, with no API key and no network. I'd check it against `reviewed_a_run1.jsonl` and run it a few times to make sure its answers are stable.
- **Check the problem, not just the element.** Right now a finding gets credit for naming the right element even if it complains about a different problem.
- **Fix misses like `s10-p2`.** Both prompts name the shifted "A document is shared with you" row word for word and describe the problem correctly, but the critic drew its box around the row above, so the boxes barely overlap (0.02) and the tool gives no credit. Loosening the overlap rule for everything would bring back wrong matches elsewhere. The fix I'd try: allow a box that's about a row off only when the finding quotes a long, exact label. It doesn't change A vs B, since both prompts miss it the same way.
- **Get designer verdicts on one B run.** Then KR wouldn't be the only measure of wrong findings for the candidate.
- **An audit command.** Every matcher bug here was found by reading its output by hand, and nobody will do that when prompt C comes in. A second command next to `compare` would print only the matches that look suspicious.

## How I used AI

I built the tool in Cursor. I used Claude Code on the side as a thinking partner: checking Cursor's numbers against the raw data, and drafting and refining many of my prompts to Cursor. The exact numbers I gave Cursor to lock the tests (like "planted hits for A should be 43 42 41 43 44") came from those Claude Code checks, which is why they show up in the Cursor transcript without a source. I often dictate my prompts so they may be formatted unusually. The full Cursor transcript is in `CURSOR_TRANSCRIPT.md`.

These are the mistakes we caught by checking output against the data:

- The first planted matcher got 31/51 because labels were cut off in the findings (`"Partiall..."` vs `"Partially paid"`).
- The short label `"Pro"` stole credit on s13 from the price and feature issues.
- Claude Code suggested breaking ties by the longest label. That fixed s13 but then gave the `"Failed"` badge finding on s15 to the wrong issue. The final rule prefers a label that's quoted in the finding.
- The first KR matcher was only 12/20 right against the designer's verdicts on A run 1. After tuning it was 14/16.
- My first draft of `REPORT.md` said A caught slightly more planted issues than B (42.6 vs 41.8). Before submitting, I questioned whether our count was actually more accurate than the teammate's. Checking turned up real catches the matcher wasn't counting, so its numbers were too low. After fixing two of those misses and recounting more loosely, A and B came out about even every time, so recall is a tie. The answer is still KEEP, because B makes twice as many known rejections.

Treating the critique engine as a stand-in for the designer's taste (so known rejections are the harm, not finding count), the worst-beats-best rule, and the written-rules-win rule were my calls.

## Where I stopped

All six build steps are done and tested (41 tests). It took roughly 5–6 hours across a few days. Known limits are listed under Confidence in `REPORT.md`.
