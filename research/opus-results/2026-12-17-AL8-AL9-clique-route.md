# AL8 / AL9 — a clique-pigeonhole route: refutes the disguised queens members in ≤ 13 ms and fires exactly where ω > k (36 / 36 as predicted)

Tasks (todo.md):

- **AL8:** a clique-pigeonhole route (a (k+1)-clique in the colouring graph, recovered as in AK6, refuted by a capacity / pigeonhole certificate) decides AK4's disguised UNSAT members (Q5 at 4, Q7 at 6) in under 1 s. It declines Q6 at 6 and Q8 at 8, where the largest clique has k vertices.
- **AL9** (complement audit): the route fires only where a clique exceeds the colour count. It should never fire on AH4's Mycielski sources (triangle-free), fire on AK11's random graphs exactly where ω > k, fire on queens as AL8 predicts, and give no wrong answers.

**Verdict: both confirmed.**

- **Accuracy:** across 36 blinded sources the route fired on exactly the 9 where ω > k. All 9 certificates were accepted by v4's capacity check, and nothing was wrong.
- **Queens:** Q5/4 is refuted in 0.006 s and Q7/6 in 0.013 s. The union needed 4.5 s and 9.2 s (AK4).
- **Mycielski:** the route never fires (ω = 2).
- **Cost:** at most 0.018 s per source.

## Route (`experiments/claude_al8_clique_route.py`)

It works from blinded clauses, using no variable numbers, signs or clause order.

1. **Structure.** AK6's colouring-structure recovery gives each vertex's colour literals, the colour names and the edges.
2. **Clique.** An exact maximum clique of the recovered graph (`networkx.max_weight_clique`, unit weights).
3. **Certificate.** If the clique has more than k vertices, take k + 1 of them and emit a verifier-v4 `capacity_hall` certificate:
   - **pigeons:** their at-least-one clauses (source clauses, disjoint variables);
   - **holes:** one per colour, holding the clique's colour-a literals with capacity 1, justified by `subsets` (every pair's edge-conflict clause is in the source);
   - k holes for k + 1 pigeons.

   It is checked in-process by `verify_certificate_v4.check_capacity`.
4. **Otherwise** the route declines. It never answers SAT.

**Sources:**

- AK4's 8 queens sources and AH4's 8 Mycielski sources (blinded; sha256 = their manifests);
- AK11's 20 random-graph colourings.

ω was computed independently on each canonical graph. Load average was about 19–20.

## Results

Results are in `experiments/results/al8-clique-route/` (`run.json`, `run.jsonl`).

**Queens (AL8):**

| source | truth | k | ω | route | CPU |
|---|---|---|---|---|---|
| Q5 / 4 | UNSAT | 4 | 5 | **UNSAT** (v4 ok) | 0.006 s |
| Q5 / 5 | SAT | 5 | 5 | declined | 0.002 s |
| Q6 / 6 | UNSAT | 6 | 6 | declined (largest clique 6 ≤ 6) | 0.004 s |
| Q6 / 7 | SAT | 7 | 6 | declined | 0.005 s |
| Q7 / 6 | UNSAT | 6 | 7 | **UNSAT** (v4 ok) | 0.013 s |
| Q7 / 7 | SAT | 7 | 7 | declined | 0.008 s |
| Q8 / 8 | UNSAT | 8 | 8 | declined (largest clique 8 ≤ 8) | 0.015 s |
| Q8 / 9 | SAT | 9 | 8 | declined | 0.018 s |

**Audit (AL9):**

| family | sources | ω > k (expected firings) | route fired | wrong |
|---|---|---|---|---|
| AK4 queens | 8 | 2 | 2 | 0 |
| AH4 Mycielski | 8 | 0 (ω = 2) | 0 | 0 |
| AK11 random G(n, 0.45) | 20 | 7 | 7 | 0 |
| **all** | **36** | **9** | **9 (36 / 36 as predicted)** | **0** |

**On the random graphs,** the route refutes the χ − 1 colouring wherever ω = χ (G1, G2, G3, G5, G6, G8, G9). It declines the three where ω < χ: G0 (ω = 3, χ = 4), G4 and G7 (ω = 4, χ = 5). Those are exactly the instances whose refutation needs more than a clique.

## Conclusion

- **AL8 is confirmed.** The clique-pigeonhole route recovers the colouring structure from blinded clauses and refutes AK4's disguised UNSAT queens members, Q5/4 and Q7/6, with v4-checked capacity certificates in at most 13 ms. It correctly declines Q6/6 and Q8/8, whose largest cliques equal k.
- **AL9 is confirmed.** On 36 sources across three families it fires exactly where ω > k: 9 times, never on the triangle-free Mycielski graphs, with no wrong answer and at most 18 ms per source.
