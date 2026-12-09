# W3: learn a modular vertex equation once and reuse it

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task W3.
Base commit: `1e57ead9`.

* **Code:** [`experiments/claude_w3_equation_reuse.py`](../../experiments/claude_w3_equation_reuse.py).
* **Output:** [`run.json`](../../experiments/results/w3-equation-reuse/run.json).
* **Replay (about 4 min):** `python3 -m experiments.claude_w3_equation_reuse`.
* **Process note.** The first run crashed while serializing the cache size
  (tuple keys). It is now measured with `repr`.

## Method

**Cold comparator.** V110's `linear_modq` search with V118's per-clause
enumeration, checked by V105's W1-corrected checker. That checker
brute-forces every vertex term.

**Canonical key of a vertex.** Each local clause is written positionally:
every literal becomes (group rank, literal position in its group, sign).
The groups are ranked by a column signature, the multiset of
(position, sign) over the clauses, and ties keep the input order. A
literal outside the vertex's groups disables reuse for that vertex.

**Why reuse is sound.** Equal keys mean positionally identical clause sets,
so the two vertices have the same allowed tuples, positionally. An equation
valid on one is valid on the other under the positional map. The reuse
checker therefore **brute-forces one representative per key class** in
each certificate, and checks every other vertex term by key equality plus
positional coefficient equality. Groups are still checked as in W1:
present, and pairwise disjoint.

**Arms:**

* **cold:** no cache;
* **within:** the cache lives for one source;
* **cross:** the cache persists across the whole sequence of 48 sources.

Every step is charged inside the 10 s `trial()`: key construction, lookup,
storage, discovery for misses, and checking.

**Sources:** Tseitin mod q with an explicit charge table, at
q = 3 (d = 5, 6, 7) and q = 5 (d = 3, 4, 5), on v = 30 and 60 vertices.
Each comes as the original, a signed renaming, a **charge-perturbed copy**
(vertex 0's charge + 1, which is still UNSAT), and that copy renamed.

## Results (0 wrong; 48 / 48 UNSAT in every arm)

| arm | total CPU (48 sources) | per-source vertex brute forces (median) | hits (cross arm, after the first source of a setting) |
|---|---|---|---|
| cold | 49.6 s | every vertex (30 / 60) | — |
| within | 49.1 s | 14–21 classes | 11–46 of 30 / 60 |
| **cross** | **40.6 s (−18 %)** | **14–21** | **all 30 / 60** for renamed and perturbed copies |

By degree, for the original sources at v = 60:

| q, d | tuples per vertex | cold | within | cross |
|---|---|---|---|---|
| 3, 5 | 243 | 0.24 s | 0.21 s | 0.18 s |
| 3, 7 | 2,187 | 2.71 s | 2.81 s | 2.44 s |
| 5, 5 | 3,125 | 3.66 s | 3.41 s | **3.02 s** |

At v = 60 the renamed and perturbed copies run 2.1–2.8 s in the cross
arm, against 2.7–3.8 s cold.

* **Reuse is sound and catches renamings and perturbations.**
  * Signed renamings hit on every vertex, because canonical keys are
    positional and literal-level.
  * The **perturbed charge table produces a different equation.** In all
    12 original/perturbed pairs, exactly one vertex's local clauses change,
    its key changes, and its set of valid equations changes.
  * That vertex still hits in the cross arm, because its new relation
    coincides with another vertex's class: the same orientation pattern
    and charge. Key equality guarantees that this is the identical
    relation.
* **The gain is modest: 18 % across sources, about 0 % within one
  source.** After V118, discovery is cheap, and key construction plus the
  remaining one-per-class brute force dominate. Within one source, 14–21
  classes cover 30–60 vertices, but building the keys costs about as much
  as it saves.
* **Storage:** the cross-source cache reaches 113 classes and about 7.8 MB
  (repr bytes) after 48 sources.
* **No certified gains under the 10 s deadline.** Every arm decides all
  48. The cost reduction would matter only at sizes beyond this panel.
