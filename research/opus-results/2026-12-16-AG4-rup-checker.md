# AG4: An independently written array-indexed RUP checker (`verifier/verify_rup_array.py`) accepts exactly the twelve AC1 proofs that `verify_certificate.check_rup` accepts and rejects every corrupted control at the same line. It checks 1.74–1.91× faster (158.6 s against 288.8 s over all twelve). With the noon audit's discovery times, the same four proofs fall under 10 s for both checkers (3.6–6.3 s new, 5.5–9.7 s old), so the faster check alone adds no decision. A portfolio gain needs AG3's single-check path too

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG4.

## Checker (`verifier/verify_rup_array.py`, new; nothing existing changed)

**Same acceptance rule as check_rup.**
* Clauses are added first. Tautologies are skipped, and an all-false clause makes the state inconsistent.
* A line is implied iff one of these holds:
  * the state is inconsistent;
  * a literal of the line is already true at level 0;
  * propagating the line's negation reaches a conflict.
* An implied empty line accepts, and an implied non-empty line is added. The first line that is not implied rejects, and running out of lines rejects.

Whether propagation reaches a conflict is independent of propagation order, so each line's verdict matches check_rup's.

**Representation.**
* Literal l becomes index 2v + (l < 0).
* One value array covers all literal indices, and the watch lists are lists of lists.
* The propagation loop uses no dictionaries.
* Counters record propagated literals, watch visits and clauses added.

## Panel (`experiments/claude_ag4_rup_checker.py`)

**Inputs.** The noon audit's 12 saved CNFs and gzip proofs, with each CNF's sha256 checked against `proof-checks.json`.

**Runs.** Each checker runs in its own process, recording verdict, reason, check CPU, I/O and counters. Load was 4.5 at the start and 6.9 at the end.

**Results files:** `run.jsonl` `214c20e5…`, `run.json` `d8246a0c…`.

### Original proofs

| proof | lines | reference check (s) | array check (s) | speed-up | read + parse (s) / gz bytes | propagated literals / watch visits | noon discovery (s) | discovery + check, ref / new (s) |
|---|---|---|---|---|---|---|---|---|
| random3__164_15 | 9,066 | 3.87 | **2.02** | 1.91 | 0.03 / 138,661 | 0.48 M / 8.0 M | 1.60 | 5.46 / **3.62** |
| random3__200_6 | 12,638 | 6.62 | **3.57** | 1.86 | 0.04 / 208,198 | 0.72 M / 13.6 M | 2.23 | 8.85 / **5.79** |
| random3__200_12 | 12,085 | 6.69 | **3.59** | 1.86 | 0.04 / 194,339 | 0.68 M / 13.3 M | 2.30 | 8.99 / **5.89** |
| random3__200_2 | 13,222 | 7.31 | **3.90** | 1.87 | 0.05 / 213,416 | 0.73 M / 14.9 M | 2.40 | 9.71 / **6.30** |
| random3__200_15 | 20,015 | 15.92 | 8.35 | 1.91 | 0.08 / 338,391 | 1.13 M / 29.4 M | 5.27 | 21.19 / 13.62 |
| random3__200_11 | 20,317 | 16.14 | 8.57 | 1.88 | 0.07 / 344,369 | 1.18 M / 29.4 M | 5.77 | 21.91 / 14.35 |
| random3__200_22 | 24,861 | 24.19 | 13.79 | 1.75 | 0.09 / 429,073 | 1.44 M / 43.8 M | 9.32 | 33.51 / 23.11 |
| random3__200_24 | 25,185 | 26.39 | 14.79 | 1.78 | 0.09 / 451,329 | 1.49 M / 49.4 M | 9.77 | 36.16 / 24.56 |
| random3__200_20 | 27,693 | 29.27 | 15.57 | 1.88 | 0.10 / 474,365 | 1.58 M / 50.3 M | 11.18 | 40.45 / 26.75 |
| random3__200_7 | 35,612 | 49.53 | 28.41 | 1.74 | 0.12 / 616,237 | 2.06 M / 87.9 M | 18.59 | 68.11 / 46.99 |
| random3__200_5 | 35,919 | 48.09 | 25.83 | 1.86 | 0.13 / 630,197 | 2.12 M / 86.4 M | 16.81 | 64.90 / 42.64 |
| random3__200_1 | 35,967 | 54.79 | 30.24 | 1.81 | 0.13 / 615,157 | 2.06 M / 103.5 M | 18.04 | 72.83 / 48.27 |

* **Verdicts:** identical on all 12 (accepted).
* **Where the time goes:** I/O costs 0.03–0.13 s per proof, which is not the bottleneck. Checking cost scales with watch visits, about 0.3 µs each in the array checker.

### Controls (both checkers, every proof)

| control | construction | verdict, both checkers | same rejecting line |
|---|---|---|---|
| early | first lemma with one literal's sign flipped (the first flip the reference rejects: line 0, literal 0 on all 12) | reject "lemma not RUP" | 12 / 12 |
| final_drop | final empty clause removed | reject "no empty clause" | 12 / 12 |
| final_unit | final empty clause replaced by a unit | reject "no empty clause" | 12 / 12 |
| sat | the proof against the noon SAT control (clauses satisfied by all-true) | reject "lemma not RUP" at the same lemma | 12 / 12 |
| bare | the empty clause alone | reject "lemma not RUP: ()" | 12 / 12 |

`run.json` reports `all_controls_same: false`. That is only the reason string's format: the reference prints a tuple, the new checker a list. The lemma shown is identical in all 60 cases, and every control is rejected by both checkers.

**On the "early" control.** The corrupted line is the very first lemma. It is necessary in the sense that the reference rejects the proof there, but it is not a line whose corruption is noticed only later. A later-noticed corruption (a line that stays RUP but breaks a later one) was not constructed.

## Reading

* **Same acceptance on these traces, at about 1.85× the speed.** The gain comes from array indexing in place of `dict.get` in the inner loop. The checker was written independently of check_rup and V18 (the same two-watched-literal method, different code).
* **No portfolio gain by the check alone.** Using the noon discovery times, discovery plus check is under 10 s for the same four proofs with either checker. The faster checker widens the margin (3.6–6.3 s against 5.5–9.7 s) but decides nothing new.
* **The worker would need AG3's change too.** It currently checks twice and searches a normalized order (AG3). A single check with this checker after discovery as parsed would put those four at about 3.6–6.3 s at noon load, which is the only path to a portfolio gain here.
* **The other eight stay above 10 s** even with free checking, because discovery alone is 5.3–18.6 s.

## Files

* Checker: `verifier/verify_rup_array.py`
* Panel: `experiments/claude_ag4_rup_checker.py`
* Results: `experiments/results/ag4-rup-checker/run.jsonl`, `run.json`
