# R4 — Admissible is not sufficient: coupled guards

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `3dfb5175`.
* **Command (50 CPU s):** `python3 -m experiments.claude_r4_coupled_guards`
* **Code:** [`experiments/claude_r4_coupled_guards.py`](../../experiments/claude_r4_coupled_guards.py).
  It reuses A3's `graph_family` and `recover_graph`, and A4's
  `minimal_covers` and `evaluate_cover`, so every cover goes through the
  certified repair path.
* **Output:** [`experiments/results/claude-r4-coupled-guards/run.jsonl`](../../experiments/results/claude-r4-coupled-guards/run.jsonl).
  The full dump holds the smallest example: its canonical source clauses,
  the checked original model, and both covers.

## Construction

The base is A3's one-group family with one fresh disagreeing bit per edge
$(a_{2i}, a_{2i+1})$, k edges, and r = max(4, 2k + 2). All endpoints fit the
positive orientation, and A2's premise holds.

For each edge, add two required width-3 odd-parity tables. Each selector
carries exactly the demand of the named port.

* $T1_i = [a_{2i}, N, N]$, where $N$ is the mate of $a_0$. It fits **only the
  negative** orientation.
* $T2_i = [a_{2i+1}, P, P]$, where $P = a_{2k}$ is a free endpoint. It fits
  **only the positive** orientation.

What each deletion does:

* **Deleting $a_{2i}$:** $T1_i$ survives through $N$ and $T2_i$ through
  $P$. A4's test therefore calls the cover **admissible**. But the group's
  single orientation must be negative for $T1_i$ and positive for $T2_i$,
  so the **strong kernel is UNSAT**.
* **Deleting $a_{2i+1}$:** both tables survive in the positive orientation,
  and the cover decides SAT.
* **For k edges:** all $2^k$ minimum covers are admissible, and exactly one
  of them decides.

`swap = True` exchanges the roles within each pair, so no fixed tie-break can
be right on both variants.

## Results

The panel has k ∈ {1, 2, 3}, swap and no-swap, SAT seed `[]` and UNSAT cube,
canonical and signed 612383: 24 inputs.

| k | clauses (SAT / UNSAT) | minimum covers | admissible | admissible but strong-UNSAT on the SAT source | deciding (SAT source) | greedy on SAT sources (4 presentations) |
|---:|---|---:|---:|---:|---:|---|
| 1 | 5,504 / 8,482 | 2 | 2 | **1** | 1 | SAT 2, undecided 2 |
| 2 | 10,572 / 16,166 | 4 | 4 | **3** | 1 | SAT 1, undecided 3 |
| 3 | 17,264 / 26,290 | 8 | 8 | **7** | 1 | SAT 1, undecided 3 |

* **The smallest counterexample** is k = 1, no swap, canonical. It has
  sha256 `ea1477becb78…` and 5,504 clauses. The original is SAT: a Z3 model
  was checked on every clause and saved, with 217 true variables.
  * Minimum cover {a0}: admissible, strong UNSAT, weak SAT, so undecided.
  * Minimum cover {a1}: admissible, strong SAT, so SAT with a lifted model.
* **Comparison of choice rules on the 12 SAT inputs:**
  * Minimum cover and minimum admissible cover pick the same sets here.
    Across the 12 inputs they offer 56 covers, of which 44 lose every strong
    model.
  * Greedy (greedy + reverse-delete) decides 4/12 and leaves 8/12 undecided.
    Which one it gets right depends on the presentation, with swap and
    shuffle each flipping the outcome.
* **UNSAT sources:** every minimal cover refutes them (56/56), and greedy
  does too (12/12).
* **No verdict was wrong** on any cover or arm.

## What does suffice

**Oriented admissibility.** A cover is good iff there is an orientation $o$
of each repaired group such that every required table keeps a retained port
whose type fits $o$.

* **One private group.** The strong kernel has a single orientation variable,
  so this test is exactly strong-kernel satisfiability. Under A2's pinned
  premise each retained type's orientation does not depend on the cover, so
  it can be checked per orientation from the recovered classes. It
  identifies the unique deciding cover on all 12 SAT inputs. That follows
  from the construction and matches strong_sat.
* **Complexity once o is fixed.** The kept set K must be independent in the
  disagreement graph and must hit, for every required table T, the set
  $C_T(o)$ of its eligible types.
  * With single-type guards ($|C_T(o)| = 1$) this is polynomial. The guards
    force keeps, their neighbours are forced into the cover, and König
    handles the rest (A3/A4).
  * With three-type tables it is the problem "independent set hitting every
    set". That problem encodes 3-SAT (variable pairs as edges, clauses as
    sets). With A5's arbitrary-graph encoding, the cover choice is then as
    hard as SAT in general. **This hardness is a sketch.** It is not
    instantiated as CNFs here.

## Conclusions

1. **A4's sufficiency conjecture is refuted.** An admissible minimum cover
   can have an UNSAT strong kernel while the source is SAT. The smallest
   example has one disagreement edge and two coupled guard tables.
2. **The failure grows with size.** With k coupled pairs, $2^k - 1$ of the
   $2^k$ admissible minimum covers lose every strong model.
3. **Safe rule for one group:** choose a minimum cover that is oriented
   admissible. Across several groups or multi-type tables, the cover choice
   itself becomes a constraint problem. The decision then has to come from
   the original source, not from a local tie-break.
