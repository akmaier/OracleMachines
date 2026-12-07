# F7 — Two repaired groups

Written by Opus (Claude Opus 5.5), 2026-12-07. This follow-up was added after F4.

* **Base revision:** `2891a7d7`.
* **Command (38 min wall):** `python3 -m experiments.claude_f7_two_groups`
* **Code:** [`experiments/claude_f7_two_groups.py`](../../experiments/claude_f7_two_groups.py).
* **Output:** [`experiments/results/claude-f7-two-groups/run.jsonl`](../../experiments/results/claude-f7-two-groups/run.jsonl).

## The F4 dispatcher misses the disjoint union of two groups

Take two groups on disjoint variables with no cross tables at all. These are
`free_free`, two copies of A3's single-edge group, and `coupled_free`, an R4
coupled group plus a free group. The F4 dispatcher **runs out of budget** on
all four presentations.

The cause is in discovery. Discovery stops at the first group whose
completion fails, so F1's capture saw only one group, and the other group was
left to greedy. Each group alone is decided.

**Fix: capture every group.** A completion hook records each group's classes
and anchor, then continues with the greedy completion (or the anchor). Every
group and every required block is then visible.

## Two arms on the panel

The panel has two bases. Cross tables have the form `[x_A, y_B, y_B]` with
x, y ∈ {a0, a1, N, P}: a0 and a1 are the edge endpoints (positive), N is the
mate of a0 (negative only), and P is a free positive endpoint. The panel
includes the empty set, all 16 single tables and all 120 pairs, each canonical
and signed 612383, for 548 inputs. These are 516 SAT and 32 UNSAT, by Z3.

1. **Orientation 2-SAT (`joint_route`).**
   * For each group and orientation, compute F1's cover on that group's intra
     tables.
   * Each cross table becomes a clause over the orientation Booleans,
     satisfied by (g, o) if the cover X_g(o) keeps an eligible o-type.
   * Solve by 2-SAT, force the covers, and let the router decide and lift.
2. **Group states (`state_route`).**
   * A group state is a pair (orientation, inclusion-minimal cover) that is
     feasible on the group's intra tables.
   * Search jointly over the product of states against the cross tables.
   * Force the chosen covers, and let the router decide and lift.
   * If no joint state exists, force the minimum covers and leave the
     decision to the router. That case is never claimed as UNSAT.

## Results

| base | inputs (SAT / UNSAT) | orientation 2-SAT: SAT decided | orientation 2-SAT: not decided | **group states: SAT decided** | group states on UNSAT | F4 dispatcher (empty and single sets) |
|---|---|---:|---:|---:|---|---|
| free_free | 274 / 0 | 201 | 73 (65 declined, 8 budget) | **274/274** | — | 32 decided, **2 budget** (the empty union) |
| coupled_free | 242 / 32 | 173 | 69 declined (SAT) + 32 UNSAT | **242/242** | 32/32 budget, no joint state | 32 decided, **2 budget** (the empty union) |

* **Orientation 2-SAT with per-group covers is incomplete.** The smallest
  counterexample is a single cross table `[a0_A, a0_B, a0_B]` on `free_free`,
  canonical. The source is SAT. Each group's cover is fixed before the cross
  tables are seen, and here it deletes a0 in both groups, so no orientation
  satisfies the table. Across the panel this arm leaves 142 SAT inputs
  undecided, 134 declined and 8 by budget. Every answer it gives is correct.
* **The group-state arm decides every SAT input,** 516/516, with lifted
  models checked by `trial()`. It tries at most 13 joint states and takes at
  most 0.38 s per input. It also decides the four disjoint unions that F4
  missed.
* **UNSAT is the open gap.** On all 32 UNSAT sources no joint state exists.
  The forced fallback does not refute them within 10 s. The router's weak
  bound under one cover choice cannot refute a source whose infeasibility
  only shows up across choices. "No joint state" is **not** a source
  refutation. It only says that no repair of this shape works. The UNSAT
  pairs (for example `N_A/N_B` with `N_A/P_B` on `coupled_free`) need an
  argument over all covers. Refuting them would require deriving the
  orientation constraints from the source itself, such as the weak kernel of
  every state.

## Scope and cost

* There are only two groups, and cross tables span exactly two groups. The
  state product grows as the product of the state counts, which is
  exponential in the number of groups. F9 shows the general multi-group
  problem is NP-hard. For bounded state counts and tables over at most two
  groups, the product could be replaced by a binary CSP, but that CSP is NP
  in general as well.
* Inclusion-minimal covers are enumerated exhaustively. Each group here has 2.
