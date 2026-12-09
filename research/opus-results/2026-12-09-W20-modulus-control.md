# W20: negative control for occurrence-count moduli

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W20.

* **Code:** [`experiments/claude_w20_modulus_control.py`](../../experiments/claude_w20_modulus_control.py).
* **Output:** [`run.json`](../../experiments/results/w20-modulus-control/run.json).
* **Replay:** `python3 -m experiments.claude_w20_modulus_control` (about 2 min).

## Setup

**Premise under test (W8b):** the modulus is among the most common numbers
of exactly-one groups a variable occurs in.

**Constructions.** All are Count-type with 2n blocks, for q = 3, 5:
UNSAT with n = 31 / 51, SAT with a planted cover at n = 30 / 50. Each also
appears as a renamed copy.

| construction | blocks |
|---|---|
| mixed | sizes q and 2q, 70 % of them 2q |
| multiples | sizes q, 2q and 3q in equal numbers |
| dummy | the plain size-q family, plus one dummy exactly-one pair (b, d_b) per block variable b with a fresh d_b |

**Arms** (10 CPU s each):

* W8b's blind step alone;
* V109's step given the true q (comparator);
* W8b's frozen route.

## Results (0 wrong, 0 SAT certified)

| construction (×2 with renamed) | candidates (q = 3; q = 5) | blind step | given q | W8b route |
|---|---|---|---|---|
| mixed, UNSAT | [6, 3]; [10, 5] | 4 / 4 | 4 / 4 | 4 / 4 |
| multiples, UNSAT | [6, 3, 9]; [5, 10] | 4 / 4 | 4 / 4 | 4 / 4 |
| **dummy, UNSAT** | **[2, 5, 6]; [2, 7, 8]** | **0 / 4** | 4 / 4 | **0 / 4** |
| SAT siblings, all | | 0 / 12 | 0 / 12 | 0 / 12 |

## Findings

**Mixed and multiple block sizes do not defeat the rule.**

* The true q still occurs as a count, so it is a candidate.
* Composite or wrong candidates such as 6, 9 and 10 are tried and fail
  first, at a cost of milliseconds.

**The dummy construction defeats it completely.**

* A dummy pair contributes two exactly-one groups, (b, d_b) and
  (−b, −d_b). Every block variable then occurs in q + 2 groups.
* q is therefore never a candidate. The blind step and the W8b route decide
  0 of 4.
* With q given, V109 decides all 4. The q-combination of the element
  groups alone is a valid certificate; the dummy groups simply get weight 0.

**Consequence.** Occurrence counts are a heuristic. Two inexpensive
remedies were not tested here:

* add every prime that divides an occurrence count, or differences of
  counts, as a candidate;
* recompute counts on a core of groups after removing groups of size 2
  whose second variable occurs nowhere else.

Neither affects soundness. Certificates are still checked.
