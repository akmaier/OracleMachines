# V31: a new class of original CNFs — k-colourings of chained cliques

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V31.

* **Freeze commit:** `3b2c9c07`, holding
  [`manifest.json`](../../experiments/results/claude-v31-clique-chains/manifest.json):
  96 presentations of 48 bases, 0 excluded, committed before inspection.
* **Replay command (~60 min):** `python3 -m experiments.claude_v31_clique_chains`
* **Code:** [`experiments/claude_v31_clique_chains.py`](../../experiments/claude_v31_clique_chains.py).
* **Output:** [`run.json`](../../experiments/results/claude-v31-clique-chains/run.json),
  [`run.jsonl`](../../experiments/results/claude-v31-clique-chains/run.jsonl).

## Construction

**Graph.** L cliques in a path, with consecutive cliques sharing t
vertices. The variants are:

| kind | cliques | truth |
|---|---|---|
| `sat` | all of size k | SAT, colourable clique by clique |
| `unsat` | one clique of size k + 1 | UNSAT; restricted to that clique it is PHP(k + 1, k) |
| `pert` | a `sat` graph plus random edges between non-adjacent cliques | by Z3 |

**CNF.** Standard k-colouring: at-least-one and at-most-one colour per
vertex, and edge exclusion per colour. Truth by Z3.

**Panel.** L ∈ {4, 8, 16, 32}, k ∈ {3, 4}, t ∈ {1, 2}. Each base also
appears as one signed shuffle.

**Routes**, each run through `trial()` with a 10 s budget:
* F114;
* V16's composite (recursion, then F114);
* V21's composite (orientation step, then F114).

## Results (unique sources: decided in both presentations / one / none)

| kind | truth | F114 | F114 + V16 recursion | F114 + V21 orientation |
|---|---|---|---|---|
| sat (16) | SAT | 11 / 5 / 0 | **13 / 3 / 0** | 11 / 5 / 0 |
| unsat (16) | UNSAT | 8 / 0 / **8** | 8 / 2 / 6 | 8 / 0 / 8 |
| pert (16) | SAT (10) | 6 / 2 / 2 | 7 / 2 / 1 | 6 / 2 / 2 |
| pert | UNSAT (6) | 3 / 1 / 2 | 3 / 1 / 2 | 3 / 1 / 2 |

**First size L not decided** (F114 / with V16):

| family | F114 | with V16 |
|---|---|---|
| sat, k = 4, t = 1 | 16 | **none** (recovered by the recursion) |
| sat, k = 4, t = 2 | 8 | 8 |
| unsat, k = 4, t = 1 and t = 2 | **4** | **4** |
| unsat, k = 3 | none | none |
| sat, k = 3 | none | none |
| pert (all) | 16 | 16 |

**Deciding steps.**
* F114 decides everything it decides in this panel with the cycle-repair
  router.
* V16's recursion decides 12 presentations.
* V21's orientation step decides **none**, because these sources have no
  clash groups.

## Reading

* **The new class reproduces V8's pigeonhole boundary exactly.**
  * A (k + 1)-clique that must be k-coloured is PHP(k + 1, k).
  * With k = 3 (PHP(4,3)) every route decides at every length.
  * With k = 4 (PHP(5,4)) no route decides at any length, from L = 4.
  * This matches V8, where PHP is decided for n ≤ 3 and declined from
    n = 4.
  * The chain around the clique changes nothing. The obstruction is local.
* **Separator structure transfers partially.**
  * The recursion recovers the SAT 4-colourings with single-vertex
    sharing (t = 1) at every length.
  * With t = 2 the 2-vertex cuts expand to 2k = 8 colour variables, above
    the recursion's cap, so L ≥ 8 is missed.
* **Presentation sensitivity appears again.** 5 SAT bases are decided in
  only one presentation under F114. That is the cycle router again (V3,
  V13), which V17's relabelling addresses.
* **The orientation route does not transfer.** It is specific to the
  repair-group families.
