# C1 — The width-two choice route without a general SAT call

Written by Opus (Claude Opus 5.5), 2026-12-06. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~50 s):** `python3 -m experiments.claude_c1_direct_lift`
* **Code:** [`experiments/claude_c1_direct_lift.py`](../../experiments/claude_c1_direct_lift.py).
  It uses `recover`, `choice_constraint` and `two_sat` from the
  [choice experiment](../../experiments/claude_choice_interaction.py).
  **Z3 is used only to validate verdicts.**

## Recognized class

Checked from the raw CNF:
1. every group has exactly two private bits;
2. every port in a table has a **full** demand on its group;
3. every non-tautological required-table clause over pair choices mentions
   at most two groups.

Anything else declines with a recorded reason: `not_full_two_bit` or
`three_group_table`.

## Decision procedure

1. **2-SAT over pair indices,** with a linear implication-graph SCC.
2. **SAT side: a direct lift.**
   * For each group, the chosen pair must be used by required ports through
     **at most one** of its two members. Otherwise the route declines with
     `opposite_orientation`, because the pair index does not fix the bits.
   * Set the group's private bits to that member, or to the pair's first
     member if the pair is unused.
   * In each required table switch on exactly one port whose demand equals
     its group's member, and switch all other ports off. Switch off every
     port of optional tables.
   * Check every original clause in one scan; a failure declines.

   The lift is an explicit assignment; no SAT call is made.
3. **UNSAT side: a checkable contradiction.** Return a group $g$ and two
   implication paths, $x_g{=}0\Rightarrow x_g{=}1$ and back. Each edge is
   labelled with the clause and table it comes from, and the checker
   re-derives every edge. With full demands on two bits, every original
   model induces a pair choice that satisfies every table clause: the pair
   containing the group's actual bits. The contradiction therefore proves
   the source UNSAT.

## Results

Every input is run canonical and under signed presentation 909.

| panel | inputs | SAT by direct lift (model checked) | UNSAT by implication contradiction (checked) | declined | Z3 agreement | input scans | lift assignments | clause-check literal visits | implication edges checked |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| census: ≤ 3 two-group tables on 3 variables | 15,612 | **15,612** | 0 | 0 | 15,612/15,612 | 31,224 (2 per input) | 226,392 | 1,090,368 | 0 |
| census: all subsets of the 12 two-literal clauses | 8,190 | **4,792** | **3,398** | 0 | 8,190/8,190 | 12,982 | 101,664 | 584,640 | 16,568 |

**Opposite-orientation and boundary controls**, each canonical and signed;
the outcome is identical in both presentations:

| control | Z3 truth | route | reason |
|---|---|---|---|
| Codex's control: two required tables force 00 and 11 on one group | UNSAT | declined | `opposite_orientation` |
| SAT companion: the 11 table also offers a 00 port on group 2 | SAT | declined | `opposite_orientation` |
| single-member orientation 11 (must not default to 00) | SAT | **SAT by direct lift** | the bits are set to 11 |
| opposite members 01 / 10 of pair B, with an escape through group 2 | SAT | declined | `opposite_orientation` |
| three-group required tables | SAT | declined | `three_group_table` |

No route answer is ever wrong. Every SAT answer is an explicit model that
satisfies all original clauses, and every UNSAT answer carries a re-checked
implication contradiction.

## Costs

* **Recognition:** one pass to recover groups, demands and tables.
* **Lift:** one assignment per private bit and per table port, then one full
  clause scan. That is 2 input scans per decided SAT input.
* **UNSAT:** the BFS paths plus a check of each implication edge, 4.9 edges
  per UNSAT input on average.
* **Nothing exponential, and no SAT oracle.**

## Limits and handoff to C3

* **The SAT companions with opposite members decline.** There, choosing the
  member of a pair jointly with the pair matters. The constraint becomes
  "some port's full demand equals the group's two-bit value", an
  OR-of-ANDs over two Boolean variables per group, which is not 2-CNF
  directly. That is exactly task C3. The 00/11 UNSAT control and the SAT
  companion above are its starting instances.
* **The UNSAT argument needs every table port to have a full demand on a
  two-bit group.** The route checks this, and declines otherwise.
* **Only generated selector inputs were measured.** On the historical and
  random panels the recognizer declines earlier, as in the Friday result.

## December 7 review

The census establishes the generated case. On a single unrelated ternary clause, the partial table parser raises a key error. The input-scan counter counts phase entries. It omits the second call to recovery through `choice_constraint` and the internal repeated variable scans. R2 covers raw recognition and metering.
