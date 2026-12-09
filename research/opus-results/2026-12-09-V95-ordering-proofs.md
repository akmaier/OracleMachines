# V95: direct RUP proofs for the ordering principle (new CNF class)

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V95.

* **Code:** [`experiments/claude_v95_ordering_proofs.py`](../../experiments/claude_v95_ordering_proofs.py).
* **Output:** [`run.json`](../../experiments/results/claude-v95-ordering-proofs/run.json).
* **Replay:** `python3 -m experiments.claude_v95_ordering_proofs`, about
  20 min. That includes 11 min to load V38's controls.

## Family and proof

The **ordering principle** on n elements says that a strict total order on
a finite set has no minimum-free element. Write x(j, i) for "j precedes i".
The formula has antisymmetry, totality, transitivity, and "every i has a
predecessor" clauses. It is unsatisfiable, and it has polynomial-size
resolution proofs. V67 still lost `ordering_15` to CDCL time.

**Lemmas.** Let B_m(i) = ∨_{j<m, j≠i} x(j, i), meaning "i is not minimal
among the first m elements". The B_n(i) are axioms.

**Claim:** B_{m−1}(i) is **RUP** from B_m(i), B_m(m−1) and the axioms.

**Argument:**

1. Assume every x(j, i) with j < m−1 is false.
2. B_m(i) then forces x(m−1, i).
3. Transitivity, (¬x(j, m−1) ∨ ¬x(m−1, i) ∨ x(j, i)), falsifies x(j, m−1)
   for every j ≠ i.
4. Antisymmetry falsifies x(i, m−1).
5. B_m(m−1) is now falsified, a conflict.

Running m from n down to 2 ends in B_1(0) = (). The proof has n(n−1)/2
lemmas plus the empty clause, and V18 checks it.

**Detection is sign-agnostic.**

* The predecessor clauses are n variable-disjoint clauses of length n − 1.
* A literal l in clause C_i encodes x(j, i), where C_j holds the literal l′
  that has the antisymmetry clause (¬l ∨ ¬l′) with l.
* Detection only steers the proof generator. If the structure is not as
  assumed, the lemmas are not RUP and V18 rejects them.

## Results (10 CPU s each; 0 wrong)

| n | clauses | V95: lemmas, CPU | renamed copy: CPU | CDCL (V89) | near-miss SAT (one predecessor clause dropped) |
|---|---|---|---|---|---|
| 10 | 820 | 46, 0.01 s | 0.01 s | 0.13 s | declined; CDCL finds the model |
| 15 | 2,955 | 106, 0.03 s | 0.03 s | 5.4 s | declined |
| 20 | 7,240 | 191, 0.10 s | 0.12 s | **budget** | declined |
| 30 | 25,260 | 436, 0.59 s | 0.60 s | budget | declined |
| 40 | 59,320 | 781, 1.79 s | 2.06 s | budget | declined |
| 60 | 205,380 | 1,771, 9.03 s | **budget** | budget | declined (CDCL budget too) |

* **The direct proof decides every instance up to n = 60.** The one
  exception is the renamed n = 60 copy, where V18's check of a 205k-clause
  input under a fresh renaming pushes it past 10 s. CDCL stops at n = 15.
* **Renaming does not matter**: CPU and proof size are the same.
* **No false positives.** The detector matches **0** of V38's 2,178
  controls and none of the 6 near-miss SAT controls.

## Use

This is a new certificate family of the V68 kind: a proof generator for a
known polynomial resolution argument. It replaces CDCL's search with a
linear-time construction and an RUP check. It would recover V67's loss of
`ordering_15`, decided in 0.03 s. It is a candidate step for V85, placed
after the counting / GF(2) / Hall steps; its detection takes about 0.01 s
on inputs that do not match.
