# D4 — Branching parameter of the exact walk search

Written by Opus (Claude Opus 5.5), 2026-12-07.

* **Base revision:** `8efd9d6f`.
* **Command (under one minute; 24 CPU s inside the searches):** `python3 -m experiments.claude_d4_branching_audit`
* **Code:** [`experiments/claude_d4_branching_audit.py`](../../experiments/claude_d4_branching_audit.py).
  It uses the router's own parity edges (`claude_repair_compose._edges_skip`),
  its walk solver (`claude_cycle_repair._solve`) and the same iterative
  deepening as `claude_challenge_claim.minimum_set_aside`.
* **Output:** [`experiments/results/claude-d4-branching/run.jsonl`](../../experiments/results/claude-d4-branching/run.jsonl),
  with per-(m, L) summaries and all 128 rows.

## Question and answer

The exact minimum-repair search branches on the distinct type labels of each
returned odd closed walk. With minimum m and at most L labels per walk, it
explores at most $\sum_{d\le m} L^d$ residual systems.

**Answer: the number of distinct branch labels is not bounded by m.**
The family below has **arbitrarily long labelled witnesses** at fixed m.
Explored states grow like $L^m$, and so do CPU and wall time.

## Witness family: THETA(L), m disjoint copies

Each copy is built as type classes over private bits:

* Two bits u and v are joined by three paths. The first is one type t* with
  u ≠ v, an *odd* edge. The other two, $P_1$ and $P_2$, each have L − 1
  types with both bits positive, *even* edges.
* Every type has a support of two fresh bits and no anchor bit. It is never
  excluded up front.
* $t^*+P_1$ and $t^*+P_2$ are odd cycles, while $P_1+P_2$ is even.

**Claim:** {t*} is the unique minimum, and every odd closed walk has at least
L labels. The proof:

* Deleting t* leaves only the even cycle $P_1 + P_2$, which is consistent.
  The repaired completion sets u = v, so t* misses both orientations and the
  set-aside is valid.
* Deleting any type on $P_1$ leaves the odd cycle $t^*+P_2$, and likewise for
  $P_2$. So no other single deletion works.
* The cycle space of a theta graph has three cycles. The odd ones have length
  L each.

With m disjoint copies, the minimum is exactly the m copies of t*.

**Checks:**

* The search returns exactly the set of t* copies on all 128 runs.
* For m ≤ 2 with at most 40 types, brute force confirms that no smaller
  deletion set is consistent (56 runs).
* Each run uses one of 8 random relabellings of bits and type order. These
  move t* within the walk's label list.

## Measurements

Each cell aggregates the 8 relabellings.

| m | L | types | explored nodes min–max | max labels on one walk | distinct labels seen (max) | CPU max (s) | wall max (s) |
|---:|---:|---:|---|---:|---:|---:|---:|
| 1 | 3 | 5 | 3–5 | 3 | 3 | 0.0001 | 0.0001 |
| 1 | 9 | 17 | 3–11 | 9 | 9 | 0.0004 | 0.0004 |
| 1 | 33 | 65 | 6–34 | 33 | 33 | 0.004 | 0.004 |
| 1 | 65 | 129 | 65–66 | 65 | 65 | 0.019 | 0.019 |
| 2 | 3 | 10 | 10–18 | 3 | 8 | 0.0004 | 0.0004 |
| 2 | 9 | 34 | 51–91 | 9 | 26 | 0.005 | 0.005 |
| 2 | 17 | 66 | 126–318 | 17 | 50 | 0.038 | 0.038 |
| 2 | 33 | 130 | 1,089–1,123 | 33 | 98 | 0.281 | 0.281 |
| 2 | 65 | 258 | 1,783–**4,291** | 65 | 194 | 2.26 | 2.26 |
| 3 | 3 | 15 | 26–58 | 3 | 13 | 0.002 | 0.002 |
| 3 | 9 | 51 | 375–820 | 9 | 43 | 0.071 | 0.071 |
| 3 | 17 | 99 | 615–**5,220** | 17 | 83 | 0.92 | 0.92 |

* **Depends on both m and L.**
  * At fixed m = 1, the label count per walk equals L, and the worst-case
    node count grows linearly in L.
  * At m = 2 the maximum is 4,291 nodes at L = 65, against L² = 4,225.
  * At m = 3 it is 5,220 at L = 17, against L³ = 4,913.
  * The minimum over relabellings is much lower. When t* happens to be tried
    first, the search is short. So the cost depends on presentation, but
    the worst case follows $L^m$.
* **CPU and wall time agree** to within 0.3%. The run is single-threaded
  with no I/O, and the time tracks explored nodes at about 0.2–0.5 ms per
  residual system for these sizes. Each node re-solves the parity system in
  time linear in the number of types.
* **The bound is tight for this rule.** The rule explores at most
  $\sum_{d\le m} L^d$ nodes, which is O(L^m) for L ≥ 2. The theta family
  realizes Θ(L^m) in the worst relabelling.

## Is there a better parameter?

**Not for this branching rule.** But the dependence on L is an artefact of
branching on walk labels, not of the problem, at least for one subclass.

* **Single-edge types.** On this family every type contributes exactly one
  parity edge, because its support has two bits. Minimum type deletion is
  then *signed-graph balancing*: delete edges so that every cycle is even.
  * It reduces to **edge bipartization** by subdividing even edges.
    Undeletable anchor edges become m + 1 parallel paths.
  * Edge bipartization is fixed-parameter tractable in the solution size
    alone, in O(2^m · m · |E|²) by iterative compression (Guo, Gramm,
    Hüffner, Niedermeier, Wernicke, JCSS 2006).
  * So on this class a different algorithm is FPT in m. **This is cited,
    not implemented or verified here.**
* **Types with larger supports.** These label several parity edges at once,
  and the problem becomes a labelled (group) deletion problem. Whether it is
  FPT in m is **open**, and the distinct-label bound is not established.

## Conclusion

The exact walk search is XP in m and FPT only in the combined (m, L). Theta
gadgets give arbitrarily long labelled witnesses at fixed m, with measured
worst-case work tracking L^m.

**Next falsifiable step:** implement iterative-compression edge bipartization
for single-edge-type inputs. Show that its node count on THETA(L)^m is
independent of L, and compare it on A3's graph families.
