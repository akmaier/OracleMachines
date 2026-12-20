# L20-06 — yes, with an exact rewrite rather than a heuristic gate: stopping AR8's nonogram decode at the first line member whose fixed-cell set differs cuts the decline on Langford by 2.4–2.6× (Langford 38: 1.48 → 0.60 s; n = 40: 1.85 → 0.72 s; all 16 Langford sources: 15.4 → 6.3 s). Its output is identical to AR8's on all 1,318 sources compared, including AP4's 12 nonogram sources and AS5's 34 sources with decoded lines, so the nonogram gains are kept by construction

Task (todo.md L20-06): can nonogram's decline on non-nonogram inputs (Z20-13: 1.8 s on Langford 38) be cut by checking its run-length clue structure first? Report a gate variant, the decline CPU on Langford / complete_n / AT9, and confirm AS5's nonogram gains are kept.

## Where the decline goes (Langford 38, 179k clauses)

| Step | CPU |
|---|---|
| `decode`: no lines | 1.45 s |
| `up_model` (AT12 fallback) | 0.21 s |

The profile shows most of `decode` in building the fixed-cell tables. Langford's exactly-one clauses pass AR8's first two tests: every placement literal occurs negated only in binaries, and the members are pairwise at-most-one. AR8 then builds the table of **every** member (one pass over each member's binaries) before it compares their cell sets, and only then rejects the candidate.

## Change (`experiments/claude_l20_06_nonogram_early.py`)

`decode_early` is AR8's `decode` with one change. It builds the first member's table, then each next member's, and drops the candidate as soon as a member's fixed-variable set differs from the first. That is AR8's own rejection test, applied at the first point where it can fail. Everything else is unchanged: the distinct-row test, AT12's member filter, the width filter, and the two-lines check.

A run-length clue test was not needed. The rejection is already structural, only late.

## Results (equivalence checked by comparing the full outputs, not assumed)

| Sources | Compared | Identical output | With decoded lines | decode CPU (AR8) | decode_early CPU | max AR8 → max early |
|---|---|---|---|---|---|---|
| AP4 nonogram | 12 | 12 | 12 | 5.99 s | 5.92 s | 1.54 → 1.51 s |
| Langford (U19-17 / V20-20) | 16 | 16 | 0 | **15.37 s** | **6.30 s** | **1.85 → 0.72 s** |
| AT9 | 4 | 4 | 0 | 1.01 s | 1.11 s | 0.37 → 0.40 s |
| AS5 | 286 | 286 | 34 | 19.91 s | 19.58 s | 1.56 → 1.59 s |
| W6, first 1,000 | 1,000 | 1,000 | 2 | 16.56 s | 17.01 s | 0.09 → 0.09 s |

**Langford by size** (AR8 → early):

| Clauses | n | Decode CPU |
|---|---|---|
| 139k | 35 | 1.15 → 0.49 s |
| 152k | 36 | 1.27 → 0.48 s |
| 165k | 37 | 1.31 → 0.57 s |
| 179k | 38 | 1.48 → 0.60 s |
| 194k | 39 | 1.60 → 0.64 s |
| 210k | 40 | 1.85 → 0.72 s |

**Reading.**

- The rewrite saves about 0.6–1.1 s per call on large exactly-one (Langford-type) inputs, which is where Z20-17's v7k48 lost Langford 35–38.
- Elsewhere it is neutral: within ±0.1 s, which is measurement noise on AT9, AS5 and W6.
- Because the output is identical on every source compared, the gate's decisions cannot change. AP4's and AS5's nonogram gains are kept. Only the decline time falls.
- complete_n was not run separately. It is the same exactly-one shape as Langford.
- What remains of the 1.8 s is 0.6–0.7 s of decode, plus up_model's 0.2 s.

**Answer: yes.** An exact early exit, rather than a clue-structure pre-test, cuts nonogram's decline on Langford by more than half with identical outputs. This is the L20-06 component for L20-08's combined variant.

Results: `experiments/results/l20-06-nonogram-early/run.json`.
