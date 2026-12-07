# A2 — Anchored repair is exactly vertex cover, under a pinning premise

Written by Opus (Claude Opus 5.5), 2026-12-06. Status: **ready for review**.

* **Base revision:** `9b8cb5f7`.
* **Command (~6 s):** `python3 -m experiments.claude_a2_vertex_cover`
* **Code:** [`experiments/claude_a2_vertex_cover.py`](../../experiments/claude_a2_vertex_cover.py).

## Statement

**Setting.** A group has private bits; a demand type is a consistent partial
assignment. Fix an observed anchor $A$.
* A type is **retained** if it does not miss both $A$ and its complement on
  the bits they share.
* A deletion set $D$ of retained types **admits a completion** if some total
  assignment $x\supseteq A$ makes every retained type outside $D$ fit $x$ or
  its complement on the type's support.

**Premise (P): every retained type overlaps $\mathrm{supp}(A)$.** The
overlap then fixes each type's orientation:
* a type agreeing with $A$ on the overlap is *positive*;
* a type agreeing with the complement is *negative*.

**Normalize** by complementing the negative types. The **disagreement graph**
$G$ joins two normalized types that assign opposite values to some bit.

**Theorem.** Under (P), $D$ admits a completion **iff** $D$ is a vertex cover
of $G$.

*Proof.*
* (⇐) If $T\setminus D$ has no edge, the union of its normalized types is a
  consistent partial assignment, because consistency of literal sets is
  pairwise. Every normalized type agrees with $A$ on its overlap with
  $\mathrm{supp}(A)$. Extending $A$ by that union, and arbitrarily
  elsewhere, gives an $x$ that every normalized type fits. So every original
  type fits $x$ or its complement.
* (⇒) Let $x\supseteq A$ be a completion. A positive type cannot fit the
  complement of $x$ on its nonempty overlap with $\mathrm{supp}(A)$, so it
  fits $x$. Symmetrically, a negative type fits the complement. So every
  normalized type in $T\setminus D$ fits $x$. Two adjacent normalized types
  cannot both fit $x$, so every edge has an endpoint in $D$. ∎

**The premise is necessary.** If a retained type is disjoint from the
anchor's support, its orientation is free.
* The smallest counterexample, found by the exhaustive search below: anchor
  $\{+1\}$, retained types $\{+1\},\{+2\},\{-2\}$.
* The empty deletion admits a completion, with $x_2=1$ fitting $\{+2\}$ and
  the complement fitting $\{-2\}$.
* Yet $\{+2\}$ and $\{-2\}$ disagree, so the empty set is not a vertex cover.

## Exhaustive check (3 bits, signed)

The search covers:
* every anchor, i.e. all 26 nonempty partial assignments on 3 bits;
* every set of up to 3 further types;
* every deletion set.

A completion is decided by enumerating all total assignments extending the
anchor, independently of the graph. Each instance is repeated under a random
signed bit relabelling.

| quantity | count |
|---|---:|
| instances (anchor + type set) | 68,276 |
| instances satisfying (P) | 50,588 |
| deletion sets checked | 696,996 |
| … under (P): completion ⇔ vertex cover | **452,292 / 452,292** |
| … without (P): mismatches | 33,336 of 244,704 |
| answers changed by signed relabelling | 0 |

## Recovery from original clauses, without generator labels

Each group's types and anchor are recovered with `discover()` on the
physically normalized CNF: the anchor is the most frequent complementary
pair. Then (P) is checked and $G$ is built. The inputs are canonical and
signed 612383, with both seeds.

| family | r | bits | types / retained | (P) | edges | degree sequence | shape |
|---|---:|---:|---|---|---:|---|---|
| paired defects | 2 | 9 | 14 / 12 | yes | 1 | 1,1 | matching |
| paired defects | 5 | 19 | 29 / 24 | yes | 2 | 1,1,1,1 | matching |
| paired defects | 8 | 30 | 44 / 36 | yes | 4 | 1×8 | matching |
| guarded star (A1), k = 7 | 8 | 33 | 44 / 36 | yes | 7 | 7,1×7 | star |

All 16 rows (4 families × 2 seeds × 2 presentations) give identical shapes.
The paired family yields exactly $\lfloor r/2\rfloor$ disjoint edges, so its
minimum cover equals the minimum found in the Tuesday result. The guarded
star yields the star whose unique minimum cover is the centre, which A1
showed to be the verdict-losing choice.

## Consequences

* **Within (P), local repair is vertex cover on $G$.** For bipartite $G$,
  which includes the matchings and stars here, a minimum deletion is
  computable by matching (König). That is task A3.
* **Minimum cover is not verdict-safe.** As A1 shows, the minimum cover can
  empty a required table. A3/A4 must combine the cover with the source-level
  "every required table keeps a port" condition.
* **Outside (P)** the problem is different: unpinned components choose their
  own orientation. Recognition must check (P) first, which costs one scan of
  the retained types against the anchor's support.

## Limits

* The exhaustive check covers 3 bits and at most 4 types. The theorem is
  proved for all sizes.
* "Admits a completion" is the parity-system condition used by the repair.
  It does not include the certificate's extra demand that deleted types miss
  both orientations. A deleted type that happens to fit the completion could
  instead be re-admitted, which only shrinks $D$.
