# W86: certificates for weak PHP under the adder at-most-one

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W86.

* **Code:** [`experiments/claude_w86_adder_proof.py`](../../experiments/claude_w86_adder_proof.py)
* **Command:** `python3 -m experiments.claude_w86_adder_proof`
* **Output:** [`run.json`](../../experiments/results/w86-adder-proof/run.json)

This closes the half of W82 that was left open.

## Encoding

V72's adder at k = 1 is a balanced binary tree.

* Each internal node N computes add(A, B) from its children's output bit
  vectors, using fully defined gates: xor2, and2, xor3 and majority.
* The leaves are the hole literals.
* At the root, the comparator forces every output bit S[i] with i ≥ 1 to
  false, so S ≤ 1.
* W68 showed the encoding is **not** UP-exclusive. A pairwise exclusion is
  not RUP: two true inputs leave the gates undetermined.

The module rebuilds the encoding and records its tree. The rebuilt CNF
**equals V72's clause for clause**; this is asserted for every n.

## Lemmas

All lemmas are on one hole; the other holes reference it.

1. **Comparator units.** (¬S_root[i]) for i ≥ 1, emitted from the top bit
   down. Each is RUP from the comparator chain.
2. **T(N), top-down, for each internal node N = add(A, B).** Given that
   N's bits above position 0 are false:
   * the units (¬A[i]) and (¬B[i]) for i ≥ 1;
   * the clause (¬A[0] ∨ ¬B[0]).

   Each lemma is derived by V89's CDCL **on N's gadget alone**: N's gate
   clauses, plus the facts and the lemma's negation as units. The
   gadget's RUP lines, each extended by the lemma's literals, are emitted
   before the lemma, as in W46. A gadget has O(log m) clauses. The
   standalone verifier checks every emitted line, so the search affects
   only the proof's length, not its correctness.
3. **U(a, N) = (¬x_a ∨ S_N[0]), bottom-up, for each leaf a and each
   ancestor N.** It is RUP. With ¬S_N[0] assumed:
   * U(a, child) gives the child's bit 0;
   * T(N) gives the sibling's bit 0 and all higher bits false;
   * the gates then force the carry false and S_N[0] true, a conflict.
4. **Finish.** With the T and U lemmas in place, the hole is
   UP-exclusive:
   * x_p true makes, at every ancestor of p, the sibling's bit 0 false;
   * each x_q in that sibling subtree then becomes false through
     U(q, sibling).

   W66's 2m + 1 lines then finish the refutation.

**Size.** O(m log m) lines for the U lemmas, plus the gadget proofs for
the T lemmas, which are polylogarithmic per node. That is polynomial
overall and close to m log m in practice.

## Results

The standalone verifier checks every certificate.

| n | clauses | proof lines | certificate | verify CPU | capacity route (W68) |
|---|---|---|---|---|---|
| 8 | 1,105 | 79 | verified | 0.01 s | 0.04 s |
| 16 | 4,801 | 174 | verified | 0.04 s | 0.16 s |
| 32 | 20,161 | 381 | verified | 0.20 s | 0.61 s |
| 64 | 82,945 | 828 | verified | 0.84 s | 3.2 s |
| 128 | 337,153 | 1,787 | verified | 3.8 s | **timeout** |

* **All 5 certificates verify,** including n = 128, where the route's
  search times out. CDCL fails on all of them (W68).
* **Lines per hole literal:** 8.8 at n = 8, 13.9 at n = 128. That fits
  m log m growth.

## Scope

* **Status of the two boundary encodings:**
  * binary through XOR has an O(m²) certificate (W82);
  * the adder has an O(m log m) certificate (this task).
* So W68's boundary encodings, though not UP-exclusive, still have
  polynomial certificates. They need encoding-specific lemmas before
  W66's scheme applies.
* **The T lemmas use solver calls** on O(log m)-size gadgets. Writing
  their gate-level derivations explicitly, as W63 / W70 did for the
  commander, is not done.
