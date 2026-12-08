# V7: reusable work across source queries — warm against cold component caching

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V7.

* **Base revision:** `c4938426`.
* **Replay command (~16 min):** `python3 -m experiments.claude_v7_component_cache`
* **Code:** [`experiments/claude_v7_component_cache.py`](../../experiments/claude_v7_component_cache.py).
* **Output:** [`run.json`](../../experiments/results/claude-v7-component-cache/run.json).

## Setup

* **Decision procedure.** The same in every arm:
  * R1's separator S, found by `find_separator`;
  * the components of the primal graph minus S;
  * for each boundary value β, the separator-only clauses and each
    component's message "SAT under β?".
  * SAT models are lifted, completed with false, and checked on the
    original clauses. Every verdict is compared with V3's Z3 truth.
* **Cache entry.** A component's full boundary table: 2^|B_c| DPLL calls on
  a miss.
* **Cache key (V6, Theorem 3).**
  * A colour-refinement signature over the literal/clause incidence graph.
    Boundary literals are coloured apart, and each literal is linked to its
    complement.
  * A **hit** requires an explicit signed renaming φ, built from the
    colours and **verified** as φ(C) = C′ on clause sets.
  * A signature match without a verified φ is a charged near-miss.
  * Key construction, matching, verification and misses are all charged to
    the query.
* **Arms.**
  * cold: an empty cache per query; within-query reuse is still allowed.
  * warm: one unbounded cache across queries.
  * warm_capped: LRU at a quarter of warm's peak bytes, which is the
    same-memory comparison against recomputation.
* **Orders.**
  * panel: each base followed by its signed mate;
  * reversed;
  * seeded shuffle;
  * mates separated: all bases, then all mates.
* **Inputs.** V3's frozen panel, restricted to the 98 sources where
  `find_separator` finds a separator: sepchain and portstar plus 2
  perturbed. Each has 2 components, so 196 lookups per arm.
* **Adversarial near-matches (V6).** Each cached component is re-queried
  with one literal's sign flipped in one clause.

## Results (all 98 verdicts verified in every arm and order)

| order | cold CPU | warm CPU | warm hits / lookups | warm peak bytes | break-even (queries) | capped CPU | capped hits | capped evictions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| panel (mates adjacent) | 55.63 s | 56.11 s | 30 / 196 | 447 KB | never | 56.91 s | 30 | 114 |
| reversed | 58.93 s | 58.36 s | 30 / 196 | 451 KB | 2 | 59.17 s | 30 | 122 |
| shuffled | 59.85 s | 58.60 s | 30 / 196 | 450 KB | 12 | 59.25 s | 14 | 142 |
| mates separated | 58.93 s | 58.77 s | 30 / 196 | 447 KB | 81 | 60.14 s | **0** | 144 |

* **First-query cost** is the same warm and cold (0.04–0.19 s, depending on
  which source comes first).
* **Charged near-misses:** 0. **False hits:** 0. Every hit carried a
  verified renaming.
* **Adversarial near-matches:** 166 per order. **0 signature collisions**,
  so none even reached the verification step.

## Why only 30 hits

Every signed mate is isomorphic to its base, so all 98 mate lookups could
hit. They don't, because **R1's separator choice depends on the labels.**
`find_separator` takes the smallest-labelled articulation point or the
first 2-separator in label order. Only **15 of 49** base/mate pairs choose
corresponding separators under the shuffle map; the other 34 cut
differently. 15 pairs × 2 components gives exactly the 30 hits. Within
those 15 pairs every lookup hit.

## Reading

* **Warm caching does not pay here.**
  * Warm and cold are within ±2 % in every order. Break-even ranges from
    2 queries to never, depending on order.
  * Each boundary table has at most 4 entries (boundary ≤ 2), and DPLL
    solves each entry quickly. A table therefore costs about as much as
    building and verifying a key: about 0.3 s per source in both arms.
  * Different random bases share no components, so reuse is possible only
    between mates.
* **Memory.**
  * Capped at a quarter of peak (about 112 KB), the cache keeps hits only
    when mates are adjacent (panel, reversed).
  * With mates separated it evicts every entry before its mate arrives:
    0 hits, slightly slower than cold because keys are still built.
* **The verified-renaming key is safe.** There were no false merges, and
  sign-flipped near-matches never collided on the signature.
* **Lever.** A presentation-invariant separator choice would let every
  mate hit. For example, choose the separator by canonical colour rather
  than by label. The same label dependence explains part of V3's
  presentation sensitivity on the separator side. It would pay only where
  components are expensive, which they are not on this panel.
