# AA18: on 90 sources from ten new base families, the frozen candidate v7k11t certifies 79 vs v7j's 64 (+15 −0, all UNSAT Tseitin mod 3 / 5); 0 wrong, 0 rejected, every certificate and model replayed by the standalone verifiers; the residual is 9 shaped-Hall SAT and 2 mod-5 one-hot sources that exceed the transcript gate's 40,000-clause bound

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AA18.

## Protocol (frozen before generation)

`experiments/results/aa18-portfolio/protocol.json` (`3cee42ba…`) was committed in `5d153feb` before any source was generated. It records:

* **candidate:** v7k11t (`experiments.claude_x172_policy`): v7k6 (AA17's size-gated probSAT slice and X145's first-leaf ordering on v7j) with X172's gated transcript_modq route in front, verified by verifier v7;
* **comparator:** v7j (`experiments.claude_x125_policy_v7i`);
* **SHA-256 of all 15 files involved:** both policies, their dependencies, verifiers v1 / v4 / v6 / v7, verify_model and this harness;
* **the family list and seed prefix** `aa18:`;
* **the pre-stated rule:** survival = candidate-only > 0 with comparator-only = 0, 0 wrong, 0 rejected, 0 replay failures.

`run` re-checked every file hash before generating.

**Run:** one cold process per source and arm, RLIMIT_CPU = 10 s including verification, no truth label passed to the workers, arm order alternating, 3 jobs.

**Byte overlap:** every generated source was checked against the byte hashes of AA17, X170, X172, X173, X182 and X183; none overlapped.

**Replay:** every certificate and model written by either arm was re-verified in a separate process. Certificates went through `verifier/verify_certificate_v7.py` (non-v7 formats delegated to v6); models through `verify_model`. The artifact type is the arm's answer: a model is SAT, a certificate UNSAT. It was compared with generator truth where known.

**Base families (90 sources):**

| family | generator | sizes | n |
|---|---|---|---|
| shaped_hall | V54 SAT / V52 + V54 UNSAT | a = 200, 400; rates 0.5, 2 | 24 |
| planted3 | X120 planted 3-CNF | n = 200, 250 | 8 |
| php_mix | X58 PHP, mixed at-most-one encodings, X75-renamed | k = 2, 3; n = 16, 24 | 12 |
| parity | AA9 Tseitin parity | verbatim / rowequiv; n = 100, 200 | 8 |
| mod3_onehot | X144 | rowequiv; n = 40, 70 | 6 |
| mod5_onehot | X147 (q = 5) | rowequiv; n = 20, 40 | 6 |
| mod3_compact | X155 | verbatim / rowequiv; n = 40 | 6 |
| mod5_compact | X161 | verbatim / rowequiv; n = 20 | 6 |
| random3 | uniform 3-CNF | n = 150, ratio 4.26 (truth unknown) | 8 |
| adder_chain | AA5 ripple / X162 CLA / carry-select | s = 6, t = 32; renamed | 6 |

## Result (`run.jsonl` `859a5b05…`, `run.json` `e0f638dd…`)

| | n | both | v7k11t only | v7j only | neither |
|---|---|---|---|---|---|
| **all** | 90 | 64 | **15** | **0** | 11 |
| SAT | 23 | 14 | 0 | 0 | 9 |
| UNSAT | 59 | 42 | 15 | 0 | 2 |
| truth unknown (random3) | 8 | 8 | 0 | 0 | 0 |

**Survival rule met:** candidate-only 15, comparator-only 0, wrong 0 / 0, rejected 0 / 0, replay failures 0.

**By family:**

| family | both | v7k11t only | v7j only | neither |
|---|---|---|---|---|
| shaped_hall | 15 | 0 | 0 | 9 |
| planted3 | 8 | 0 | 0 | 0 |
| php_mix | 12 | 0 | 0 | 0 |
| parity | 8 | 0 | 0 | 0 |
| mod3_onehot | 6 | 0 | 0 | 0 |
| mod5_onehot | 1 | 3 | 0 | 2 |
| mod3_compact | 0 | **6** | 0 | 0 |
| mod5_compact | 0 | **6** | 0 | 0 |
| random3 | 8 | 0 | 0 | 0 |
| adder_chain | 6 | 0 | 0 | 0 |

**Candidate-only (15, all UNSAT, all by the transcript route):**

* mod5_onehot: 20_1, 20_2, 40_0;
* all six mod3_compact (n = 40, verbatim and rowequiv);
* all six mod5_compact (n = 20, verbatim and rowequiv).

**The residual (11), with byte hashes in `run.json`:**

* **9 shaped-Hall SAT** (a = 200 at rate 2: three; a = 400 at rates 0.5 and 2: six). Both arms time out. v7k's probSAT slice does not fire or does not find a model within its 2 s; v67 runs to its slice end. This matches X160 / X170: most shaped-Hall SAT at a ≥ 200 need breakout weights and far more than 2 s.
* **2 mod-5 one-hot rowequiv, n = 40** (`40_1`: 43,860 clauses; `40_2`: 40,260). The transcript gate does not fire, because X172 bounded it at 40,000 clauses (to keep gate CPU off W6's large pigeon formulas, where the largest gate hit then had 33,860). `40_0` (37,860 clauses) was certified by the route in 1.1 s. These two are an artefact of that frozen bound, not of the route.

## Consequence

* **The portfolio addition survives on new families:** +15 −0, with every new decision replayed by the standalone verifiers.
* **The gain is entirely the transcript route** on Tseitin mod 3 / 5 (compact encodings and rewritten one-hot mod 5).
* **No family lost anything,** including those near the size-gated probSAT and ordering changes (shaped-Hall, planted, PHP mixes, random 3-CNF).
* **The residual names two concrete next tests:**
  * shaped-Hall SAT at a ≥ 200 within the clock (the X160 / X170 line);
  * a gate bound tied to bytes per cell instead of a flat 40,000 clauses, re-checked on W6's large non-members (for the 2 mod-5 n = 40 sources).

## Files

* Code: `experiments/claude_aa18_portfolio.py`
* Results: `experiments/results/aa18-portfolio/protocol.json`, `run.jsonl`, `run.json`
