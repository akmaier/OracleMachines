# AA13: a symmetry-reduced case checker rejects an omitted orbit and an invalid symmetry; without the automorphism check it accepts a false UNSAT claim at every size

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA13.

## Construction (`experiments/claude_aa13_symmetry_cases.py`)

* **Instance.** AA3's rows (a, b, c, d) on Y9's path interface, r = 1–5, with a signed global shuffle (seed `aa13:kind:r`).
  * **unsat:** adds (¬c_{r−1}). Then a_{r−1} = 1 forces c_{r−1} = 1, a contradiction.
  * **sat:** does not.
  * c_j ↔ d_j is an automorphism of `unsat` in every row except r − 1, where (¬c) breaks it, and of `sat` in every row.
* **Case split:** all 4^r assignments of the twin variables (c_j, d_j).
* **A symmetry-reduced UNSAT certificate** consists of:
  * claimed generators, signed variable permutations;
  * one representative case per orbit, with its multiplicity;
  * per representative, a RUP refutation of CNF + case units (from V89).
* **Checker, independent of the producer:**
  1. **automorphism:** every generator maps the clause set onto itself, checked clause by clause;
  2. **orbits:** the orbit partition of all 4^r cases under the generated group is enumerated by BFS. Every orbit must hold exactly one claimed representative, each multiplicity must equal its orbit's size, and the multiplicities must sum to 4^r;
  3. **refutations:** each representative's trace is checked by `verify_certificate.check_rup` on CNF + case units.
* **Controls:**
  * **(A)** the honest certificate;
  * **(B)** one orbit deleted;
  * **(C)** an invalid generator added (negate c₀, not an automorphism);
  * **(D)** on `sat`, a **false UNSAT certificate**. Adding "negate c_j" generators merges the satisfying case (all twins true) into orbits whose least refutable member becomes the representative. It is checked with and without step 1.
* **Run:**
  * **command:** `python3 -m experiments.claude_aa13_symmetry_cases`;
  * **base:** `767f2738`.
* **Results file:** `run.json` sha256 `69ed31b1…`.

## Result

| r | cases | orbits (= 4·3^{r−1}) | valid generators | A honest | B orbit deleted | C invalid generator | D false UNSAT, full check | D without step 1 |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 | 4 | 0 / 1 | accepted | rejected (sum 3 ≠ 4) | rejected (not an automorphism) | rejected | **accepted** |
| 2 | 16 | 12 | 1 / 2 | accepted | rejected (15 ≠ 16) | rejected | rejected | **accepted** |
| 3 | 64 | 36 | 2 / 3 | accepted | rejected (63 ≠ 64) | rejected | rejected | **accepted** |
| 4 | 256 | 108 | 3 / 4 | accepted | rejected (255 ≠ 256) | rejected | rejected | **accepted** |
| 5 | 1,024 | 324 | 4 / 5 | accepted (0.07 s) | rejected (1,023 ≠ 1,024) | rejected | rejected | **accepted** |

* **The independent orbit enumeration catches an omitted case.** A missing orbit either breaks the multiplicity sum (B) or leaves an orbit without a representative. The per-orbit test would catch a compensating multiplicity too.
* **The automorphism check is the only line of defence against an invalid symmetry.**
  * Without step 1, the forged certificate passes steps 2 and 3 at every r: each orbit under the claimed group has one refutable representative of the right size, so the counting is internally consistent.
  * The orbits are wrong only because the group is not a symmetry of the CNF, and it is accepted for a **satisfiable** formula.
* **The honest producer found exactly the valid swaps** (r − 1 of r; row r − 1's swap is broken by (¬c)), and the orbit count follows: 3 orbits per symmetric row (00, 01 ∼ 10, 11) and 4 cases in the asymmetric row.

## What is complete on the finite domain, and the induction that extends it

* **Complete for each tested r.** The checker enumerates all 4^r cases, so for each r ≤ 5 its acceptance is exact: accepted ⇒ every case is refuted, because every case lies in an orbit whose representative is refuted, and refutations transport along automorphisms.
* **Extension to all r would use the product structure.**
  * The generators act row-wise and commute, so the group is a product of row groups, and the orbits are products of row orbits: 3^{r−1}·4.
  * A checker could verify per row that the generator is an automorphism and that the row's 4 cases split into its orbits. By induction over rows, the product partition then covers all 4^r cases, without enumerating them.
  * That makes orbit checking O(r) instead of O(4^r). The refutations stay one per representative, 3^{r−1}·4 of them, so a fully succinct certificate would also need a uniform refutation per orbit type.
  * This induction was not implemented here.

## Consequence

* **An omitted symmetry case is detected** by independently enumerating the orbit partition and matching representatives and multiplicities to it.
* **An invalid symmetry is detected only by checking each generator against the clauses.** Skipping that check let a false UNSAT certificate for a satisfiable CNF pass at every size tested.

## Files

* Code: `experiments/claude_aa13_symmetry_cases.py`
* Results: `experiments/results/aa13-symmetry-cases/run.json`
