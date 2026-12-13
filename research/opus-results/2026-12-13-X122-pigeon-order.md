# X122: a structure-following pigeon order closes most of the renamed / source gap on mixed k = 3 (n = 24: 18–65 s → 5.2–6.7 s), 28 / 28 verified

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X122 (growing-family bound, after X118).

## The cause, found by probes (scratch scripts; numbers below)

X118: on renamed mixed k = 3 inputs, the per-class CDCL proofs (local clauses + the verifier's tree counter) are 2.5–6.3× longer than on source order. The row guessed that variable numbering was the cause. Three probes on the X118 inputs:

| probe | G1 k = 3 n = 16, renamed (classes 333 / 1,034 local clauses) | G2 k = 3 n = 24, renamed (class of 498) |
|---|---|---|
| X118 (canonical order) | 1,789 / 2,437 lines (X118 run: 1,619 / 2,335 after trim) | 7,256 lines |
| + renumber variables by first appearance | 2,051 / 2,088 after trim (no gain) | — |
| + polarity normalization (majority sign / pigeon literal positive) | 1,841–2,140 / 2,091–2,668 (no gain) | 6,562–7,256 |
| **pigeon literals in nearest-neighbour order** | **749 / 1,054** | **1,148** |

**The decisive probe was on base bytes.** Keeping the source order but shuffling the pigeon literals over which the tree counter is built makes the proofs 20–90× longer:

* G1 n = 16: 604 / 562 → 12,123 / 11,770 lines;
* G2 n = 24: 944 / 1,369 / 459 → 34,537 / 43,978 / 42,096 lines.

**So the counter's alignment with the encoding drives the proof length,** not numbering or polarity. This is the same mechanism as X5 / W113 for tree proofs.

* The source order lists a hole's pigeons in the encoding's own order, so adjacent counter leaves are adjacent in the encoding.
* The canonical order sorts them by refined colour, which loses that adjacency.

## Change (`experiments/claude_x122_canon_renumber.py`; X118's worker otherwise unchanged)

* **The walk.** Per class, the representative's pigeon literals are reordered by a **nearest-neighbour walk on the hole's primal graph**:
  * start at the first literal in canonical order;
  * next = the unvisited pigeon literal at the least graph distance from the current one, ties broken by canonical position.
* **Every member of the class gets the same position permutation,** so its signed reference still matches; `verify_certificate_v4` checks this.
* **Renaming-invariant.** The walk depends only on the canonical order and the hole's structure.
* **Inputs.** X118's 28, regenerated deterministically; all 28 byte hashes equal X118's.
* **Run:**
  * **command:** `python3 -m experiments.claude_x122_canon_renumber WORKDIR`;
  * **base:** `7e127a41`.
* **Results file:** `run.jsonl` sha256 `1b1ef6f6…7716`.

## Result: 28 / 28 certificates verified

| input (renamed) | total CPU, X118 → X122 | proof lines | CDCL + trim | verify |
|---|---|---|---|---|
| G1 k = 3, n = 12 | 4.6 → **1.1 s** | 2,864 → 855 | 2.7 → 0.39 s | 1.5 → 0.21 s |
| G1 k = 3, n = 16 | 8.2 → **2.8 s** | 3,954 → 1,648 | 4.7 → 1.3 s | 2.6 → 0.69 s |
| G1 k = 3, n = 24 | 64.5 → **5.2 s** | 10,651 → 1,974 | 37.6 → 1.7 s | 24.5 → 0.90 s |
| G2 k = 3, n = 16 | 6.4 → **2.9 s** | 4,148 → 1,970 | 3.8 → 1.4 s | 1.9 → 0.64 s |
| G2 k = 3, n = 24 | 34.0 → **6.7 s** | 10,943 → 3,177 | 19.7 → 3.2 s | 12.3 → 1.3 s |
| G3 k = 3, n = 16 | 6.7 → **2.8 s** | 3,974 → 2,247 | 4.1 → 1.6 s | 2.0 → 0.60 s |
| G3 k = 3, n = 24 | 17.8 → **5.7 s** | 7,121 → 3,315 | 10.6 → 3.0 s | 5.4 → 0.92 s |
| G1 k = 2, n = 32 (control) | 4.4 → 2.6 s | 1,472 → 948 | 1.5 → 0.40 s | 0.82 → 0.34 s |

* **Renamed proofs are now within 1.0–1.3× of the source-order proofs.** At n = 24: G1 1,974 vs 1,659, G2 3,177 vs 2,438, G3 3,315 vs 2,875. They were 2.5–6.3× in X118.
* **On base bytes the walk is neutral:** lines within ±6%, CPU within +0.5 s. The split does not fire there, so the source order is kept, and the walk only reorders it.
* **What remains on renamed n = 24:** ordering (1.5–1.9 s) and the 5.2–6.7 s route as a whole. That fits a 10 s clock only if the earlier policy slices do not consume it first.

## Consequence

* **The mixed k = 3 frontier was an alignment artefact of the canonical order.** With a structure-following pigeon order, the shape route certifies every renamed mixed input here up to n = 24 in ≤ 6.7 s.
* **A policy step remains: v7f.** It would be v7e with the walk in the shape route, which changes certificates (the pigeon order of each hole), so it needs its own frozen manifest. It should possibly also route mixed instances to the shape route before the tree slice and construct (X118's second lever). Then it should be paired cold with v7e on fresh renamed mixes. This is added as X123.

## Files

* Code: `experiments/claude_x122_canon_renumber.py`
* Results: `experiments/results/x122-canon-renumber/run.jsonl`
