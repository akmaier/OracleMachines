# V68: direct per-hole proofs for counter comparisons

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V68.

* **Code:** [`experiments/claude_v68_direct_proofs.py`](../../experiments/claude_v68_direct_proofs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v68-direct-proofs/run.json).
* **Replay:** `python3 -m experiments.claude_v68_direct_proofs`, about
  30 min. It runs on V62's frozen panel of 118 instances and checks each
  hash.

## Method

Each capacity hole is proved by refuting the source's at-most-c counter
together with an at-least-(c+1) counter that the checker builds itself
(V62). Instead of searching for that refutation with CDCL, the prover
follows the structure of the two counters.

1. **Checker counter.** The counter is either `sequential` (V62's) or
   `tree`. A tree counter is an at-least totalizer over V, built in the
   same order with a balanced split. Its registers are r_j = "at least j
   of the node's leaves", and its clauses are
   (¬r_{i+j+1} ∨ a_{i+1} ∨ b_{j+1}), with the root unit r_{c+1}. The
   checker builds either counter itself, and both have the extension
   property: registers set to the true counts satisfy them. A refutation
   therefore still proves at-most-c(V). The certificate records which
   counter was used.
2. **Supports.** The support of a source auxiliary variable is the set of
   V-variables it counts. It is computed to a fixpoint over the clauses in
   which that variable is the only positive literal. A checker register's
   support is its prefix (sequential) or its leaf range (tree).
3. **Lemmas.** For each checker register t, in order of growing support and
   level, the prover tries the lemma (¬t ∨ a) for each source auxiliary a
   with the same support, and keeps it if it is RUP. It then tries (¬t),
   and finally the empty clause.

These lemmas are the induction steps of the counter-against-counter
argument. If the empty clause is still not RUP, CDCL runs with the lemmas
already in place. The result is checked by V18; the checker is unchanged
apart from the counter choice.

## Results (10 CPU s each; 0 wrong; **0 certificates on 59 SAT controls**)

| family (UNSAT) | V66 | **V68** |
|---|---|---|
| weak PHP, Sinz (20) | 16 | **19** |
| weak PHP, totalizer (20) | 17 | **20** |
| weak PHP, subsets (7) | 6 | 6 |
| scheduling (12) | 11 | 11 |
| **total (59)** | 50 | **56** |

**No instance decided by V66 is lost.** Of the per-hole proofs, 210 were
direct and 52 used the CDCL fallback (subset encodings, which have no
auxiliary registers).

**Largest instances (n = 64 holes):**

| encoding, k | clauses | CPU | proof lines |
|---|---|---|---|
| Sinz, 2 | 41k | 0.51 s | 900 |
| Sinz, 3 | 86k | 2.3 s | 2,117 |
| Sinz, 4 | 147k | 7.95 s | 4,102 |
| totalizer, 4 | 135k | 4.6 s | 2,260 |
| totalizer, 5 | 196k | 9.85 s | 3,355 |

At k = 4, n = 64 there are 257 pigeons per hole. Proof size now grows about
linearly with |V|·k, where CDCL's search grew much faster.

## Remaining misses (3, all budget)

* **Sinz, k = 5, n = 64** (225k clauses). The remaining cost is the
  per-register RUP tests plus parsing and normalizing a 225k-clause input.
* **Subsets, k = 5, n = 4** (217k clauses). There are no registers to align
  with, and CDCL on the subset family does not finish.
* **Scheduling, subsets, k = 4, a = 400.** The machines have different
  degrees, so the holes are not isomorphic and need 8 separate CDCL proofs.

## Use

Capacity Hall with direct proofs decides 56 of 59 on V62's panel. V48's
dispatch decided 10, and none of its steps can express capacities above
one. Noise robustness is V70, and folding the step into a dispatch freeze
is V67. Emitting these certificates needs the `tree` counter in V51's
verifier, which currently builds only the sequential one; that is a small
follow-up to V64.
