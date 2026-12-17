# AH10 / AI10 (equivalence confirmed; < 5 s at n = 160 holds at moderate load, not under heavy load): A new ordering verifier, `verifier/verify_ordering_lines.py`, takes v10's certificate plus a `lines` field naming each required clause's source line and literal order. It gives v10's verdict on all 51 certificates: AF7's 30, 14 mutations of the new field, and 7 AF7 rejecting mutants with a forced `lines` field. Its fast path never accepts a certificate v10 rejects. At n = 160 it needs 4.47 s / 4.70 s of CPU at load ≈ 8 (v10: 12.75 s / 14.74 s, 2.9–3.1× faster). In the full panel, at load ≈ 21–25 from other host processes, it needs 4.35 s / 6.35 s (v10: 17.8 s / 19.6 s). So "< 5 s at n = 160" holds for both n = 160 certificates at moderate load but fails for the transformed one under heavy load

Written by Opus (Claude Opus 5.5) on 2026-12-17 for todo.md tasks AH10 and AI10 (the same claim).

## Format and verifier

**The `lines` field.** The certificate is v10's oracle-cert-10 `ordering` certificate plus a `lines` field, which v10 ignores. Line numbers count body lines after `p cnf`, from 0.

| field | content |
|---|---|
| `pred` | for each element i, the line of its predecessor clause |
| `anti[i][j]` (i < j) | the line of the antisymmetry clause |
| `trans[i][j]` | `[L, O]`: L lists the lines of (¬lit[i][j], ¬lit[j][k], lit[i][k]) for k = 0 … n−1 without i, j in order; O is a digit string giving each clause's literal order (one of 6) |

**The fast path** may only accept; otherwise v10's full check decides, unchanged. It requires all of the following:
* **Preconditions:** AF7's certificate and layout conditions. A per-line source, canonical tokens and distinct variables mean every non-empty body line is exactly one clause, which v10 indexes from that line.
* **Predecessor and antisymmetry clauses:** the named line's sorted tokens equal the clause's.
* **Transitivity clauses:** the named line's bytes equal the three canonical literals in the named order plus ` 0`. Each (i, j) block of n − 2 clauses is compared at once with C-level `map`s. No clause index is built.
* **Single-order blocks** (all orders in the block equal) are built by concatenating precomputed byte columns.

**Why acceptance implies v10 acceptance:** a named line equal to the clause is a clause v10 has indexed, and the clause has distinct, non-complementary literals.

**CLI:** it exits with `os._exit`, as AF7's does.

**Producer** (`experiments/claude_ah10_line_indexed.py`, not timed): indexes the body lines once by token set and looks up each required clause. Certificates whose source fails the preconditions, or that lack a required clause, get no `lines` field (8 of AF7's 30), and the new verifier then is v10.

## Equivalence (51 certificates, both CLIs in separate processes)

| group | count | v10 = new | fast-path accepts |
|---|---|---|---|
| AF7's certificates (24 accept, 6 reject) | 30 | 30 | 22 (every accepting one with a `lines` field) |
| `lines` mutations on n = 52 and n = 160 | 14 | 14 (all ACCEPT, by fallback) | 0 |
| AF7 mutants with the n = 52 sibling's `lines` forced in | 7 | 7 (5 REJECT, 2 ACCEPT) | 0 |
| **total** | **51** | **51** | **22; 0 on a v10 reject** |

**The 7 `lines` mutation kinds,** each applied to the n = 52 and the n = 160 certificate:
* two transitivity lines swapped;
* one order digit changed;
* a whole block's order changed;
* two predecessor lines swapped;
* an out-of-range line;
* a bool entry;
* a truncated list.

**Results files:** `run.jsonl` `61b2c70bae2d…`, `run.json` `bb30ca963270…`.

## Cost (CPU s, child user + system, best of 2)

**Panel at load ≈ 21–25,** caused by other host processes (node exports, a headless browser):

| n | MB | v10 | new | speed-up |
|---|---|---|---|---|
| 52 | 2.3 | 0.54 | 0.18 | 3.0× |
| 60 (12 certificates) | 3.7–3.8 | 0.75–0.99 | 0.24–0.32 | ≈ 3× |
| 130 renamed / transformed | 42.2 | 7.70 / 9.70 | 2.08 / 3.11 | 3.7 / 3.1× |
| 140 renamed / transformed | 53.5 | 10.36 / 12.48 | 2.53 / 4.08 | 4.1 / 3.1× |
| 150 renamed / transformed | 66.6 | 13.88 / 15.93 | 3.65 / 4.85 | 3.8 / 3.3× |
| 155 decoy, restored | 73.9 | 16.11 | 5.14 | 3.1× |
| 160 renamed / transformed | 81.7 | 17.84 / 19.63 | **4.35 / 6.35** | 4.1 / 3.1× |

**Spot check before the panel, at load ≈ 8** (same CLIs):

| n = 160 | v10 | new |
|---|---|---|
| renamed | 12.75 | **4.47** |
| transformed | 14.74 | **4.70** |

AF7's bulk-index verifier needed 8.3 / 9.8 s at load ≈ 4.

**Where the time goes at n = 160** (transformed, in process): JSON 0.6 s, preconditions (hash, layout, line split) 1.0 s, the 4.1 M transitivity comparisons about 3 s. In process the renamed n = 160 certificate takes 2.4 s and the transformed one 4.7 s; both use one literal order throughout, so the difference is not the general-order path (cause not isolated).

## Reading

* **Naming lines removes the clause index entirely.** It is about 3–4× cheaper than v10 at every n, and roughly twice as fast as AF7's bulk index.
* **The < 5 s bound at n = 160 is met with little margin** (4.5–4.7 s at load ≈ 8) and is lost under heavy host load. A binary `lines` encoding would remove the JSON parse (0.6 s), the remaining cheap saving.
* **Acceptance is exactly v10's by construction.** The fast path only accepts, and every refusal falls back to v10. The mutations confirm the fast path refuses every corrupted `lines` field.

## Files

* Verifier: `verifier/verify_ordering_lines.py` (new; v10 and AF7's verifier unchanged)
* Panel: `experiments/claude_ah10_line_indexed.py`
* Results: `experiments/results/ah10-line-indexed/run.jsonl`, `run.json`
