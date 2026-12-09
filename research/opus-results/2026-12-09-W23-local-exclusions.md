# W23: pair exclusions beyond unit propagation

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W23.

* **Code:** [`experiments/claude_w23_local_exclusions.py`](../../experiments/claude_w23_local_exclusions.py).
* **Output:** [`run.json`](../../experiments/results/w23-local-exclusions/run.json).
* **Replay:** `python3 -m experiments.claude_w23_local_exclusions`.

## Problem

In W22, the adder at-most-one encoding hid every pair exclusion from unit
propagation, so the modular step declined.

## Measured before the run

**Failed-literal probing over the encoder's auxiliaries is not enough.**

| group size | depth 1 | depth 2 |
|---|---|---|
| m = 6 (15 pairs) | 2 | 6 |
| m = 12 (66 pairs) | 0 | 0 |

**Local CDCL refutes every pair.**

| group size | time per pair | proof lines per pair |
|---|---|---|
| m = 6 | 0.6 ms | 6 |
| m = 12 | 2.3 ms | 27 |
| m = 24 | 4.8 ms | 49 |

## Step

For each all-positive candidate clause:

1. Take its **local clauses**: those reached from its variables by moving
   only through non-block variables.
2. Refute each pair a, b that is neither a present binary clause nor
   excluded by unit propagation. V89 runs on the local clauses plus {a, b}.
3. Check every proof line, extended by (¬a ∨ ¬b), by RUP against the source
   and the earlier lemmas, then add it.
4. Apply W8b's modulus rule and elimination. V109's checker runs on the
   source plus the derived exclusions.

**Polarity limitation.** Candidates must be all-positive. A sign-invariant
rule, candidates of length ≥ 4, was tried in the pilot and failed, because
the adder's own XOR clauses have length 4.

## Results (0 wrong, 0 SAT certified)

The inputs are Count_q, q = 3, 5, n ≈ 41 / 101 / 201, each original and
renamed: 4 UNSAT per cell. Arms run 10 s each.

| encoding, UNSAT | W23 | W8b blind step | CDCL |
|---|---|---|---|
| adder, n ≈ 41 | **1 / 4** | 0 | 4 |
| adder, n ≈ 101 | **1 / 4** | 0 | 2 |
| adder, n ≈ 201 | 0 / 4 | 0 | 0 |
| order, n ≈ 41 | 2 / 4 | 2 | 4 |
| order, n ≈ 101 | 2 / 4 | 2 | 4 |
| order, n ≈ 201 | 2 / 4 | 2 | 4 |

## Findings

**The idea works where it applies, but it is too expensive and too narrow.**

* On the original-polarity q = 3 adder inputs it builds all 41 or 101
  element groups. It refutes 488 or 1,252 pairs by local CDCL and decides
  them in 2.7 s and 7.3 s. W8b's blind step decides none of these.
* At n ≈ 101, CDCL alone decides only 2 of 4 adder UNSAT. W23's 1 is one
  of them, so W23 adds no decision over CDCL anywhere.
* **Cost dominates.**
  * q = 5 runs out of the 10 s budget at every n, at 404–514 pair
    refutations.
  * q = 3, n ≈ 201 also runs out, at 1,742 pairs.
  * The cost is about 6 ms per pair, including lemma checks, and grows
    with the number of pairs, Σ C(|group|, 2).
* **Renamed copies are never decided by W23.** This is the polarity
  limitation.

**Side observation.** W8b's blind step alone decides none of the q = 5
order inputs, though W22's full W8b route decided some at n = 61. Another
step in the route made those decisions. This was not investigated further.

## Conclusion

Local CDCL lemmas recover hidden exclusions soundly, but per-pair cost
makes them uncompetitive with CDCL at these sizes, and they are
polarity-dependent. Not recommended for a freeze. Going further would need
a cheaper encoder-level argument, such as recognizing the adder circuit and
proving its at-most-one once per isomorphism class, as V74 does for holes.
