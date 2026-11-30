# Report: should we replace prompt A with prompt B?

## Recommendation

**KEEP prompt A.** B catches about the same number of planted problems as A (42.8 vs 42.6 of 51 on average), not clearly more, and it flags about twice as many things the designer has already said are fine.

## How I judged it

The critique engine is meant to be a stand-in for the designer's taste. Nobody reviews its findings one by one; they go straight to the user and their coding agent, who act on them. So a wrong finding can get built, and a finding the designer already rejected isn't their taste.

That gives two things I can score:

- **Planted recall:** how many of the 51 planted problems a prompt catches.
- **Known rejections (KR):** how many findings match something the designer's written rules say not to flag.

Everything else is unscored, because I can't vouch for it either way.

## Evidence

Each prompt has 5 runs. Ranges are worst to best run.

| | Prompt A (current) | Prompt B (candidate) |
|---|---|---|
| Planted recall | 41–44 of 51 (mean **42.6**) | 42–45 of 51 (mean **42.8**) |
| Known rejections | 13–16 (mean **14.6**) | 25–33 (mean **28.2**) |
| Findings per run (mean) | **120** (every run) | **190.8** |
| Findings that hit a planted issue (mean) | **45.4** | **46.0** |
| Unscored findings (mean) | **60.0** | **116.6** |

The tool says KEEP because B fails both checks:

- **Recall:** B's worst run (42) has to beat A's best run (44). It doesn't. Margin **−2**.
- **Known rejections:** B's average has to be no higher than A's. It's about double. Margin **−13.6**. Even B's best run (25) is worse than A's worst (16).

B writes about 71 more findings per run than A. Of those, almost none hit a planted issue (+0.6), about 14 are known rejections, and about 57 are unscored.

### Recall is a tie however you count it

My matcher is strict, so it misses some real catches and its recall is a floor. I recounted with looser rules to see if that changes anything (script and exact rules in `notes/sensitivity.py`):

| Counting rule | A mean | B mean | B's worst minus A's best |
|---|---|---|---|
| My matcher | 42.6 | 42.8 | −2 |
| Looser text matching | 44.8 | 45.0 | −2 |
| Looser text, ignore boxes | 47.4 | 47.8 | −2 |

A and B stay within half an issue of each other, and B's worst run never beats A's best. So the decision really rests on known rejections.

## Why B breaks the designer's rules more

Prompt B tells the critic to "check that every control is self-explanatory: icon-only buttons…". That runs straight into the designer's rules saying the hamburger, overflow menu, share, heart, and cart icons are fine as they are. B averages **9.4** of these icon rejections per run, A averages **1.2**.

## Where the teammate's note went wrong

The teammate note (`notes/teammate_comparison.md`) used one run counted by eye and called B a clear win. Four problems with that:

- **One run.** They had B ahead 47 to 44 on planted problems in run 1. B does come out slightly ahead under every way I counted, but only by 0.2 to 0.4 issues on average over 5 runs. 
- **Similar percents hide twice the wrong findings.** They wrote **17 (14%)** for A and **25 (13%)** for B and called that about the same. Over 5 runs, A averages **14.6** per run and B averages **28.2**.
- **The rejection rate was also too low as a measure of "wrong."** Their 14% and 13% only counted known rejections. The designer actually rejected **37 of A's 120** findings in run 1 (**31%**). 
- **More findings isn't more catches.** B's ~71 extra findings are mostly unscored or known rejections, not planted hits.

## Where each prompt is worse

**A is worse at:** the s01 "Export" P0, where Export and New invoice are both filled primary buttons. A misses it in all 5 runs. B catches it in 3 of 5, always as finding 9 or 10, a slot A doesn't have since A stops at 6. P0 average: A **8.0 of 9**, B **8.6 of 9**.

**B is worse at:** known rejections (about double) and unscored findings (about double). Its later findings are mostly noise: findings 7–10 hit a planted issue only 1–6% of the time. Hygiene recall is slightly lower (**13.0** vs **13.4** of 18). P1 is tied (**21.2** of 24).

## How confident I am

High that B shouldn't replace A. Recall is a tie, so KEEP rests on known rejections, and B fails that by a wide margin no matter how planted hits are counted.

What could be wrong:

- **The planted matcher was hand-checked on only 3 screens** (s01, s07, s11): 13 of 14 matches correct, 13 of 14 real hits caught. The one miss (`b1-s11-8`) costs B at most 1 hit.
- **It misses `s10-p2`.** Both prompts name the right row, but their box is one row too high. This costs both prompts the same.
- **It checks the element, not the problem.** A finding can get credit for naming the right element while complaining about something else.
- **The known-rejection matcher was tuned on runs 1–4.** On A run 1, the only run with designer verdicts, it gets 14 of 16 flags right and catches 14 of 14 real rejections. On run 5, which it wasn't tuned on, it agreed with a manual review on 39 of 39 flags (3 borderline) and caught 39 of 40. That review was done by the AI (Cursor) using the designer's written rules.
- **The designer's own verdicts contradict their rules twice** (`a1-s01-6`, `a1-s17-5`). I followed the written rules.
- **Only 5 runs per prompt, and the data is synthetic.**

## What I'd try as prompt C

A's prompt with a few more finding slots, but without B's icon line. My guess is that keeps the Export catch without the icon rejections. I haven't tested it.
