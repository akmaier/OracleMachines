# AB4: the four chain cells (table / adder × canonical / random labels) separated by recognition, declined, construction and checking cost: adders are decided 60 / 60 in ≤ 0.7 s; tables 57 / 60, with the two random-label s = 6, t = 64 tables the only sources no recognizer accepts within budget, and AA16's own table refutation 29× longer than X150's x-only lemmas on the same tables

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task AB4.

## Frozen grid and budgets (`experiments/claude_ab4_cost_matrix.py`, base `84d4ef80`)

**Grid** (common to all four cells): widths s = 2, 3, 4, 5, 6; lengths t = 4, 16, 64; end restrictions R as in X150 (UNSAT: {t … 2t mod 2^s} plus three seeded extra values; SAT: that minus one reachable value). That gives 30 sources per cell, 120 in all.

**Encodings:**

* **table** = `Y11.build(s, t, R)` (AA16's domain);
* **adder** = `AA5.adder_build(s, t, R)` (X150's domain);
* **canonical** = the generators' numbering;
* **random** = a seeded signed permutation and clause shuffle.

**Recognizers:** all four run on every source, in a fixed order, each with its own 10 s budget:

1. **table_guard:** AB1's guarded AA16 recognizer;
2. **adder_guard:** AB2's guarded X150 recognizer;
3. **syntactic:** X154's ripple recovery;
4. **probing:** X184's encoding-agnostic recovery.

The pipeline takes the first that accepts. "Declined" is the CPU of the earlier recognizers that declined.

**Construction and checking:**

* exact table route: `AA16.decide` (its Y11 lemmas);
* exact adder and both blind routes: `X150.decide`, whose lemma lines use x variables only and number them identically in Y11 and AA5, mapped through the recovered literals (or the model's x / c values extended by unit propagation).

Checking is `check_rup` on the source, or every clause under the model. Each of construction and checking has its own 10 s budget.

## Result (`run.jsonl` `00f8dbd0…`, `run.json` `95c09b45…`): 0 wrong

| cell | decided (SAT / UNSAT) | route | max recognition | max declined | max construction | max checking | max proof lines | max bytes |
|---|---|---|---|---|---|---|---|---|
| table / canonical | 29 / 30 (15 / 14) | table_guard 30 | 0.31 s | 0 | 3.5 s | 7.9 s | 110,807 | 1.77 MB |
| table / random | 28 / 30 (14 / 14) | probing 28 | 6.8 s | 10.2 s | 0.07 s | 0.34 s | 3,850 | 1.78 MB |
| adder / canonical | 30 / 30 (15 / 15) | adder_guard 30 | 0.007 s | 0.0006 s | 0.16 s | 0.51 s | 19,078 | 37 KB |
| adder / random | 30 / 30 (15 / 15) | syntactic 30 | 0.016 s | 0.0016 s | 0.14 s | 0.52 s | 19,078 | 37 KB |

**Which recognizer accepts what** (each also had the exact (s, t, R) whenever it accepted):

| recognizer | table / canonical | table / random | adder / canonical | adder / random |
|---|---|---|---|---|
| table_guard | 30 | 0 | 0 | 0 |
| adder_guard | 0 | 0 | 30 | 0 |
| syntactic | 0 | 0 | 30 | 30 |
| probing | 28 | 28 | 24 | 24 |

**Status labels:** the harness labels every `None` result "budget". A real budget expiry takes about 10 s; the probing declines at s = 3 and every exact-recognizer decline take milliseconds, so they are ordinary declines.

**Undecided, and why:**

* **table / canonical, s = 6, t = 64, UNSAT:** recognized in 0.31 s and the proof constructed in 3.5 s, but checking AA16's 110,807-line Y11 refutation ran past the 10 s check budget. On the same family the x-only X150 lemmas need 3,850 lines and 0.34 s (table / random column), so the route would be decided with X150's construction.
* **table / random, s = 6, t = 64, SAT and UNSAT:** the two sources no recognizer accepts within budget. Probing runs out of its 10 s on the 1.78 MB table; the exact recognizers and the syntactic recovery decline at once.

**Recognizer gaps:**

* **Probing at s = 3 on adders:** it declines every s = 3 adder chain at once (12 / 12, both labellings, about 2 ms each). Probable cause: its end-clause filter (width-s clauses sharing a variable set) also removes the 3-variable XOR gate groups when s = 3. The syntactic route covers these.
* **Probing on canonical tables:** it misses only the two s = 6, t = 64 tables (budget).

## Reading

* **Adders, either labelling:** recognition is ≤ 16 ms and the whole route ≤ 0.7 s. The renamed cell costs the same as the canonical one, because the syntactic recovery is linear in the clauses.
* **Tables:**
  * **canonical labels:** recognition is cheap (≤ 0.31 s), but AA16's construction and check dominate. Its Y11 refutation is 29× longer than X150's x-only lemmas, which are also RUP through the table clauses.
  * **random labels:** only the encoding-agnostic probing recovery accepts them, at ≤ 6.8 s up to t = 64, s = 5, and over 10 s at s = 6, t = 64. Tables are 48× larger in bytes than adders of the same (s, t).
* **Generators no recognizer accepts within budget:** only the random-label table at s = 6, t = 64 (both truth values).

## Consequence

For AB14's union:

* use X150's x-only lemmas as the construction for both encodings (it removes the one canonical-table failure);
* for adder chains use the syntactic recovery, with probing as fallback;
* for renamed tables use probing (s ≤ 5 within the clock);
* fix probing's end-clause filter for s = 3 (require the end clauses' variable set to carry no other clauses).

## Files

* Code: `experiments/claude_ab4_cost_matrix.py` (`… summary` recomputes the table from `run.jsonl`)
* Results: `experiments/results/ab4-cost-matrix/run.jsonl`, `run.json`
