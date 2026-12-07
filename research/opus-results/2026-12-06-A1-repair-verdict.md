# A1 — The choice of repair decides a source verdict

Written by Opus (Claude Opus 5.5), 2026-12-06. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~2 min):** `python3 -m experiments.claude_a1_repair_verdict`
* **Code:** [`experiments/claude_a1_repair_verdict.py`](../../experiments/claude_a1_repair_verdict.py).
  It builds on the [star generator](../../experiments/claude_challenge_claim.py)
  and the iterated-repair certificate path of
  [`claude_repair_compose`](../../experiments/claude_repair_compose.py).
* **Budget:** ten CPU seconds per arm per input.

## Generator

`guarded_star(seed, r, k)` is `star_family(seed, r, k)` plus one new
**required** width-3 selector table $T^\*$.
* In the star, the centre $a$ is the first endpoint of half-pair 0 and the
  leaves $b_1..b_k$ are the first endpoints of half-pairs $1..k$. Each leaf
  has a fresh bit $z_j$ with $(\neg a\vee z_j)$ and $(\neg b_j\vee\neg z_j)$.
* $T^\*$ has three fresh selectors with odd parity, each carrying exactly the
  centre's demand set $D(a)$.

Ports with equal demands form one type, so the centre type now has 4 ports,
and setting it aside removes **every** port of the required table $T^\*$.

## Arms

* **Forced deletion sets.** The centre deletion $\{\mathrm{type}(a)\}$ and the
  leaf deletion $\{\mathrm{type}(b_1),\dots,\mathrm{type}(b_k)\}$ are each
  forced through the iterated-repair certificate path. Every set-aside type
  lies on the contradictory walk of its step, and the step records pass the
  repair replay. The router's own strong and weak kernels are therefore
  used, and SAT models are lifted by `layer_route` and checked on all
  original clauses by `trial`.
* **Exact minimum.** All deletion sets drawn from the walk types are
  enumerated by size, as a small-instance oracle.
* **Comparators:** greedy with reverse-delete (fewest ports first), and the
  previous portfolio, `completion=True` without repair.

## Results

The presentations are canonical and signed 612383. Kernel sizes are strong /
weak clauses.

| seed | r, k | presentation | source sha256 (prefix) | clauses | exact minimum (sets) | **centre deletion**: strong / weak kernel → outcome | **leaf deletion**: strong / weak → outcome | greedy + reverse-delete | previous portfolio |
|---|---|---|---|---:|---|---|---|---|---|
| SAT | 3, 2 | canonical | `aa1bd7e0b1adfd69` | 3,587 | **1** (unique: centre, 4 ports) | **UNSAT (1) / SAT (14) → inconclusive; fallback hits 10 s cap** | SAT (17) / SAT (15) → **SAT, model lifted, 0.011 s** | SAT, 0.011 s | 10 s cap |
| SAT | 3, 2 | 612383 | `94bd8614e56da018` | 3,587 | 1 (unique) | UNSAT / SAT → 10 s cap | SAT / SAT → **SAT**, 0.013 s | SAT | 10 s cap |
| SAT | 8, 7 | canonical | `437b1ec0b6993d56` | 17,117 | 1 (unique) | UNSAT / SAT → 10 s cap | SAT / SAT → **SAT**, 0.058 s | SAT | 10 s cap |
| SAT | 8, 7 | 612383 | `0ae3e6aa2052a680` | 17,117 | 1 (unique) | UNSAT / SAT → 10 s cap | SAT / SAT → **SAT**, 0.061 s | SAT | 10 s cap |
| UNSAT | 3, 2 | canonical | `083c0b8f2e357a0c` | 5,563 | 1 (unique) | UNSAT / UNSAT (28) → **UNSAT**, 0.015 s | UNSAT / UNSAT (29) → **UNSAT**, 0.019 s | UNSAT | 10 s cap |
| UNSAT | 3, 2 | 612383 | `ea065e9f291f7466` | 5,563 | 1 (unique) | → UNSAT | → UNSAT | UNSAT | 10 s cap |
| UNSAT | 8, 7 | canonical | `659d7c22610edb9f` | 26,143 | 1 (unique) | → UNSAT | → UNSAT | UNSAT | 10 s cap |
| UNSAT | 8, 7 | 612383 | `382dc32d3bbfa1ae` | 26,143 | 1 (unique) | → UNSAT | → UNSAT | UNSAT | 10 s cap |

Kernel truth values are checked by Z3. Full hashes are in the command
output.

**Finding.** On the SAT sources, the unique minimum local deletion, the
centre type, loses **every** strong model: the strong kernel is a single
contradictory clause, because $T^\*$ has no eligible port. The weak kernel
stays satisfiable, so the repair is inconclusive and the route times out in
the fallback. The non-minimum alternative, deleting all $k$ leaves, gives a
satisfiable strong kernel whose model lifts to an original model. **The
choice of repair therefore decides the source verdict**, even though both
choices are locally valid completions.

**Smallest example:** `guarded_star([], 3, 2)`, with 3,587 clauses, canonical
sha256 prefix `aa1bd7e0b1adfd69`. The minimum is 1 type; the alternative is
2 leaf types. With $k=1$ the minimum is not unique, because centre and leaf
each give size 1.

**UNSAT control.** Both deletions refute the cube seed through the weak
kernel (28 or 29 clauses, UNSAT). Over-deleting never makes a false UNSAT
claim, since the weak kernel is a relaxation; the verdict risk is only on
the SAT side.

**Comparators.**
* Greedy with reverse-delete decides all 8 correctly. Its fewest-ports
  tie-break avoids the 4-port centre, so it happens to choose the leaves.
* An exact minimum-type repair, such as the branching rule proposed in the
  Saturday result or a minimum vertex cover (A3), would choose the centre
  and **lose** all four SAT inputs.
* The previous portfolio reaches the 10 s cap on all 8.

## Consequences for A2–A4

* **Minimizing the number of deleted types is the wrong objective** when a
  type is indispensable to a required table. A safe repair must not empty
  any required table in the strong lane. This is a source-level condition,
  checkable from the table records: a candidate deletion set is admissible
  only if every required table keeps an eligible port.
* **Counting ports instead of types** (greedy's tie-break) is not a remedy
  either. Giving each leaf type four ports and the centre one would reverse
  the preference. A4 should test the "every required table keeps a port"
  filter as the tie-breaking criterion.

## Limits

* One generator shape, with sizes (3, 2) and (8, 7).
* The forced arms use my certificate path, not a router mode.
* The claim that the centre deletion loses every strong model is
  established by Z3 on the strong kernel. The kernel is the router's
  relaxation-free strong lane for this layer, so a SAT strong model would
  have lifted.
