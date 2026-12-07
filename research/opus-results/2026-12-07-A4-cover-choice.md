# A4 — One minimum cover does not suffice; admissibility decides which

Written by Opus (Claude Opus 5.5), 2026-12-07. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`; uses the A1–A3 results.
* **Command (~13 s):** `python3 -m experiments.claude_a4_cover_choice`
* **Code:** [`experiments/claude_a4_cover_choice.py`](../../experiments/claude_a4_cover_choice.py).

## Setup

* **Families.** A3's `graph_family` gives one private group, with one fresh
  disagreeing bit per edge between half-pair endpoints. Some families add a
  **guard**: a required width-3 table whose ports carry exactly one
  endpoint's demand. Deleting that endpoint's type then empties the table.

  | family | graph | guard |
  |---|---|---|
  | `guarded_pair` | one edge $a_0a_1$ | on $a_0$ |
  | `guarded_star_k2` | centre $a_0$, leaves $a_1,a_2$ | on the centre |
  | `guarded_star_k7` | A1's guarded star | on the centre |
  | `guarded_C6` | even 6-cycle | on $a_0$ |
  | `plain_C6` | even 6-cycle | none (control) |

  All run with the SAT seed `[]` and the UNSAT cube, canonical and signed
  612383: 20 inputs.
* **Oracle (small instances only).**
  * Recover the disagreement graph from the CNF (A2/A3).
  * Enumerate **every inclusion-minimal vertex cover**.
  * Force each one through the certified repair path. Every set-aside lies on
    a replayed contradictory walk, and the set-aside set equals the cover; 0
    certificate failures.
  * Decide the router's strong and weak kernels with Z3: SAT if strong is
    SAT, UNSAT if weak is UNSAT, otherwise undecided.
* **Criterion tested.** A cover is ADMISSIBLE if every required table
  (certificate block with `active = True`) keeps at least one enabled port
  outside the excluded ports.

## Results

| family | seed | minimal covers (minimum size, number of minimum covers) | minimum covers that decide | all covers that decide | covers losing every SAT witness | ADMISSIBLE vs strong-SAT |
|---|---|---|---:|---:|---:|---|
| guarded pair | SAT | 2 (size 1, **2 minimum**) | **1 of 2** | 1 | 1 | exact (1 adm & SAT, 1 inadm & UNSAT) |
| guarded pair | UNSAT | 2 (1, 2) | 2 of 2 | 2 | — | — |
| guarded star k = 2 | SAT | 2 (1, 1) | **0 of 1** | 1 (the 2 leaves) | 1 | exact |
| guarded star k = 2 | UNSAT | 2 | 1 of 1 | 2 | — | — |
| guarded star k = 7 | SAT | 2 (1, 1) | **0 of 1** | 1 (the 7 leaves) | 1 | exact |
| guarded star k = 7 | UNSAT | 2 | 1 of 1 | 2 | — | — |
| guarded $C_6$ | SAT | 5 (3, 2) | **1 of 2** | 2 | 3 | exact (2 adm & SAT, 3 inadm & UNSAT) |
| guarded $C_6$ | UNSAT | 5 (3, 2) | 2 of 2 | 5 | — | — |
| plain $C_6$ | SAT | 5 (3, 2) | 2 of 2 | 5 | 0 | all 5 admissible and SAT |
| plain $C_6$ | UNSAT | 5 | 2 of 2 | 5 | — | — |

Each row holds identically in both presentations. **No cover ever produced a
wrong verdict.**

## Conclusions

1. **One minimum cover does not suffice.** The smallest counterexample is
   `guarded_pair`: an SAT source with two equally small covers $\{a_0\}$ and
   $\{a_1\}$. Deleting $a_0$ empties the guard table, so the strong kernel is
   UNSAT and the weak kernel SAT, and the repair is undecided. Deleting $a_1$
   decides SAT. On `guarded_C6` the two minimum covers, the alternating
   triples, also split, 1 against 1. Tie-breaking among minimum covers
   therefore matters for the verdict.
2. **Sometimes no minimum cover is safe.** On the guarded stars the unique
   minimum cover loses, and the only deciding minimal cover is the
   non-minimum set of all leaves. This is A1's example, now confirmed by
   exhaustion.
3. **Source-level criterion: ADMISSIBLE.** Every required table must keep an
   eligible port.
   * *Necessary in general:* a required table with no eligible port becomes
     an empty strong clause, so the strong kernel is UNSAT.
   * *Sufficient on every SAT source tested:* admissible ⇔ strong kernel SAT,
     with no exceptions across the 10 SAT inputs and 26 covers. Sufficiency is
     measured, not proved. Other strong-lane interactions could break it in
     larger families.
4. **UNSAT verdicts are insensitive to the cover.** Every minimal cover
   refutes the UNSAT sources, on this panel. The set of released ports can depend on the chosen cover; the observed invariance concerns the verdict.

**Safe tie-breaking rule.** Choose a **minimum admissible** cover.
* When each guard table's ports share one type, as here, admissibility
  forbids single vertices. Vertex cover with forbidden vertices on a
  bipartite graph is polynomial: put every neighbour of a forbidden vertex in
  the cover, then run König on the rest.
* When a required table's ports span several types, admissibility becomes
  "not all of these types deleted", a hitting constraint on the complement.
  That general variant was not analysed.

## Limits

* Small graphs (at most 8 types and 7 edges), one size each; exhaustion is
  used only as an oracle.
* Decisions are taken at kernel level with Z3. Lifting of strong models to
  original assignments was verified for the same construction in A1 and A3,
  but not re-run here for every cover.
