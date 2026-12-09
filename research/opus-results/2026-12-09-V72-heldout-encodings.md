# V72: held-out at-most-k encodings for the capacity certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V72.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v72-heldout-encodings/manifest.json)
  (128 instances, seed 20261272), committed in `522defbd` before the run.
* **Replay:** about 1.5 h; first run with `--validate`, then without
  arguments: `python3 -m experiments.claude_v72_heldout_encodings`.
* **Code:** [`experiments/claude_v72_heldout_encodings.py`](../../experiments/claude_v72_heldout_encodings.py).
* **Output:** [`run.json`](../../experiments/results/claude-v72-heldout-encodings/run.json).

## Encodings

None of these four encodings was seen while V68 or V70 was developed.

| encoding | construction |
|---|---|
| bubble | k+1 bubble passes of comparators, with upward clauses only; the (k+1)-th largest output is forbidden |
| commander | groups of k+2 inputs with subset-defined unary counters per group, plus a weighted sequential adder over the groups |
| order | a sequential counter with **both** implication directions (equivalences) |
| adder | binary sums through a balanced tree of ripple-carry adders with full Tseitin XOR / majority gates, then a lexicographic comparison sum ≤ k |

**Validation before the freeze:** brute force over every input of n ≤ 7
and every k ≤ 4, checking that the formula with the inputs fixed is
satisfiable iff at most k inputs are true. There were **0 failures**.

**Panel:** weak PHP with k = 2, 3, 4 and n = 8 to 64 (up to 400k
clauses), and scheduling with a = 100, 400 and k = 2, 4. Truth is known by
construction. There are 64 UNSAT instances and 64 SAT controls.

## Results (10 CPU s each; 0 wrong; **0 certificates on 64 SAT controls**)

| encoding (UNSAT, 16 each) | V70 | V66 (CDCL per hole) | V48 dispatch | V70 per-hole proofs |
|---|---|---|---|---|
| bubble | **15** | 13 | 2 | all direct |
| commander | **15** | 15 | 2 | mostly CDCL fallback |
| order | **15** | 15 | 2 | all direct |
| adder | **14** | 14 | 2 | mostly CDCL fallback |
| **total (64)** | **59** | 57 | 8 | |

* **The capacity certificate generalizes to every unseen encoding.** Weak
  PHP is decided up to n = 64 at k ≤ 3 for all four encodings, except the
  adder at k = 3, and up to n = 32 at k = 4. The slowest decided instance
  takes 9.5 s.
* **Direct proofs carry over** to the bubble network and the bidirectional
  order encoding. In both, registers are defined by clauses with a single
  positive literal over a prefix or range.
* **Commander and adder fall back to CDCL.**
  * Commander's group counters are defined by subsets, so their supports
    are groups, which match neither a prefix nor a balanced tree range.
  * The adder's bits are XORs, so they are not monotone counts at all.

  Both are decided anyway, because one CDCL proof per instance is reused
  across isomorphic holes (V66).
* V48's dispatch decides only the smallest scheduling instances (a = 100),
  and no weak-PHP instance.

**Misses (5, all budget, 223k–340k clauses):** bubble, commander and order
at k = 4, n = 64, and the adder at k = 3 and 4, n = 64. At this size
parsing and normalizing the input, plus one proof, use the 10 s.

## Verdict

As a held-out test of the strongest recent result, V68 + V70 holds: 59 of
64 on four unseen encodings, with no SAT certificate. A tree counter split
by groups would align direct proofs with commander. For the adder, CDCL
plus reuse is enough at these sizes.
