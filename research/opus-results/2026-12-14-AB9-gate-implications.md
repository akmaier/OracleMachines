# AB9: of the seven gate implications / exclusions that hold on all of W6, three are true by construction, two are true by construction only on part of their domain (accidental beyond it, with counterexamples), and two remain unrefuted with an arithmetic reason; every counterexample is decided correctly by v7j with a checked artifact

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB9.

## What holds on W6 (AA11's per-source predicates, 3,500 sources)

**Counts:** sat_shape 324, pigeon 3,229, xor 1,253, split 36, random 859.

| claim on W6 (no exception) | kind |
|---|---|
| xor ⇒ pigeon (1,253 sources) | implication |
| split ⇒ pigeon (36) | implication |
| random ⇒ pigeon (859) | implication |
| sat_shape × split (324 / 36) | exclusion |
| random × sat_shape (859 / 324) | exclusion |
| random × xor (859 / 1,253) | exclusion |
| random × split (859 / 36) | exclusion |

## Classification (`experiments/claude_ab9_gate_implications.py`, base `2dbad9f3`; `run.json` `4ca78a72…`)

**Predicate definitions** (AA11, unchanged):

* **sat_shape:** for the largest length L ≥ 2 with c = #clauses of length L ≥ L: c ≡ 0 (mod L) and 1 ≤ c / L ≤ 8.
* **pigeon:** W84's family (variable-disjoint clauses of the overall longest length, width ≥ 3, distinct variables) is nonempty, and X56.p0 holds. p0 takes the largest L with c ≥ L + 1; if L ≤ 5 it passes ("ambiguous"), otherwise it needs c ≡ 1 (mod L) and (c − 1) / L ≤ KMAX.
* **xor:** pigeon and Y2.xor_triples.
* **split:** pigeon and Y2.artificial_split.
* **random:** uniform width w ∈ {3 … 7}, ratio m / n within 0.75–1.25 × the threshold, and not xor_triples.

**Classification:**

* **xor ⇒ pigeon:** by construction (xor is evaluated only under pigeon). Fuzz: 0 violations in 2,000 mixed CNFs.
* **split ⇒ pigeon:** by construction (split likewise). Fuzz: 0 violations.
* **random × xor:** by construction. random requires ¬xor_triples and xor requires xor_triples. Fuzz: 0 violations.
* **random ⇒ pigeon:** **by construction for widths 3–5, accidental for 6–7.**
  * Proof for w ≤ 5: random means every clause has width w and m ≥ 0.75 · 4.27 · n > w + 1. If some clause has distinct variables, W84's family is nonempty, and p0 passes (L = w ≤ 5).
  * Counterexample at w = 6: a uniform 6-CNF at the gate's ratio, n = 25, m = 1,084, (m − 1) mod 6 ≠ 0, so p0 declines. Predicates: random ✓, pigeon ✗. File `random_without_pigeon.cnf` (`3fffa616…`).
* **random × sat_shape:** **accidental.**
  * sat_shape on a uniform w-CNF needs m ≡ 0 (mod w) and m ≤ 8w; random needs m ≈ 4.27 n.
  * Both hold for tiny 3-CNFs: a counterexample with n = 6, m = 24 has sat_shape ✓ and random ✓ (and pigeon ✓). File `sat_shape_and_random.cnf` (`6155c990…`).
  * W6 has no uniform CNF that small.
* **sat_shape × split:** **by construction when the shared longest length L > 5, open for L ≤ 5.**
  * For L > 5 the two predicates select the same L when it occurs ≥ L + 1 times, and need c ≡ 0 and c ≡ 1 (mod L), which is impossible.
  * For L ≤ 5, p0 passes regardless, so a pigeonhole formula with exactly kn pigeons over n ≤ 5 holes could satisfy both.
  * **No counterexample found** in 200 constructions (k ∈ {2, 3}, n ∈ {3, 4, 5}, random six-encoding mixes, one pigeon's at-least-one clause removed). In these the hole encodings are too uniform for `artificial_split` (no two canonical classes with a coarser invariant).
  * **Unrefuted.**
* **random × split:** **unrefuted.**
  * Requires a uniform-width pigeonhole formula whose holes form ≥ 2 canonical classes under a coarser invariant.
  * 300 uniform width-3 constructions (3 holes, mixed capacities 1 / 2 with naive width-3 exclusions) never produced a split.
  * No proof of exclusion either.

**Invalid generalization of a by-construction rule.** "xor ⇒ pigeon" holds only because xor is defined under pigeon. The raw predicate xor_triples does not imply pigeon. Counterexample: AA9 Tseitin parity (n = 20, verbatim; 80 clauses, all XOR) plus eight width-6 clauses on 12 fresh variables. The longest length is 6 > 5 and (8 − 1) mod 6 ≠ 0, so p0 declines: xor_triples ✓, pigeon ✗.

## Decisions on the counterexamples (separate from coverage)

Each counterexample was decided by the frozen v7j worker (10 s, no truth label), and its artifact checked by the standalone verifiers (v4 for certificates, verify_model for models). Truth came from brute force (≤ 18 variables) or V89 CDCL.

| counterexample | truth | v7j route, CPU | artifact check | answer correct |
|---|---|---|---|---|
| random ∧ ¬pigeon (6-CNF, n = 25) | UNSAT | v67, 4.2 s | v4 ok | yes |
| sat_shape ∧ random (3-CNF, n = 6) | SAT | v67, 0.44 s | verify_model ok | yes |
| xor_triples ∧ ¬pigeon (parity + 6-clauses) | UNSAT | v67, 0.42 s | v4 ok | yes |

(An earlier run found a different sat_shape ∧ random counterexample, n = 5, m = 18, decided SAT by pair_first_pair in 0.42 s. The seeded search was later re-run with the other counterexamples.)

**Gate violations change routing, not correctness.** In all three cases the policy still decides correctly through its v67 fallback.

## Consequence

* **Executable implications that can be relied on** when composing gates: xor ⇒ pigeon, split ⇒ pigeon, random × xor; random ⇒ pigeon for widths ≤ 5; sat_shape × split whenever the longest length is > 5.
* **Accidental on W6:** random ⇒ pigeon at widths 6–7, and random × sat_shape (tiny CNFs). A union that assumes them would mis-route such inputs, though not mis-decide them.
* **Open:** sat_shape × split for longest length ≤ 5, and random × split.

## Files

* Code: `experiments/claude_ab9_gate_implications.py`
* Results: `experiments/results/ab9-gate-implications/run.json`, `random_without_pigeon.cnf`, `sat_shape_and_random.cnf`
