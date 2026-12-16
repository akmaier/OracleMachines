# AC9: A Tseitin-encoded cover circuit is interchangeable with the direct edge-predicate circuit exactly when its vertex set covers every edge. This holds for all 33,792 (graph, candidate set) pairs on 4 and 5 labelled vertices. Every failure has a distinguishing pin that selects exactly the two endpoints of an uncovered edge, with o = 0. Under signed shuffles the interface is recovered blind except for single-input buffer gates, where the input and the buffer are equivalent and only their class is recoverable (12 / 25 controls)

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AC9.

## Method (`experiments/claude_ac9_fragment_interfaces.py`, base `0afd69dd`)

**Function:** the edge predicate of G, E_G(v) = ⋁_{(u,w) ∈ E} (v_u ∧ v_w) (OpenGoat Note 1 §2; the December 16 review's control).

**Two Tseitin-encoded fragments:**

| fragment | construction |
|---|---|
| direct A(G) | one AND gate per edge; output o = OR |
| cover B(G, C) | each edge is owned by an endpoint in C (u if u ∈ C, else w); per owner c, k_c = AND(v_c, OR(owned neighbours)); o = OR(k_c) |

In B, edges with no endpoint in C are dropped. This is the "proposed substitution": a cover circuit reused for a graph its set may not cover.

**Encoding:** AND(a, b) → g gives (¬g a)(¬g b)(g ¬a ¬b); OR(xs) → g gives (¬g xs) and (g ¬x); an empty OR gives (¬g).

**Interface:** v_0 … v_{n−1} and o. Gate variables are internal.

**Interchangeable:** the projections ∃internal(A) and ∃internal(B) are the same relation on the interface. They are compared on **every** interface pin (2^{n+1}) by pinning and unit propagation, which determines every gate; it is asserted that no variable is left unassigned. When they differ, the minimum-weight distinguishing pin is reported.

**Sweep:** every graph on n = 4 (64) and n = 5 (1,024) labelled vertices × every candidate set C ⊆ V (2^n). That is 33,792 pairs, 15.5 s CPU.

**Shuffle costs:** paths P_n and cycles C_n for n = 5 … 9, each with and without a chord, using the odd vertices (plus 0 for odd cycles) as C.
1. B is signed-shuffled: variables renamed with signs, literals and clauses shuffled, seed `ac9:<graph>`.
2. Tseitin gates are recovered syntactically.
3. The interface is recovered blind: inputs are the variables no gate defines; o is the defined variable no gate uses.
4. The relation is compared with A's on every pin through the planted interface map.

**Results files:** `sweep.jsonl` `1f1c6ab6…`, `costs.jsonl` `efd83b9d…`, `run.json` `ea27dd09…`.

## Result

**Sweep:**

| n | C covers G, interchangeable | C does not cover G, not interchangeable | other |
|---|---|---|---|
| 4 | 545 | 479 | 0 |
| 5 | 12,625 | 20,143 | 0 |

* **B(G, C) and A(G) have the same projected relation if and only if C is a vertex cover of G:** 33,792 / 33,792.
* **Every one of the 20,622 failures is distinguished by a pin that sets exactly the endpoints of an uncovered edge, with o = 0.** On that pin, A is UNSAT (E_G = 1 forces o = 1) and B is SAT (the edge is not in B).

**Why** (a direct argument, matching the sweep): Tseitin fragments are functional, so ∃internal is the graph {(v, f(v))} of the circuit's function. Two fragments are therefore interchangeable iff their functions agree. B computes E_{G'} with G' = the edges having an endpoint in C. E_{G'} = E_G iff G' = G, because any missing edge (u, w) gives the pin "u, w alone" with E_G = 1 and E_{G'} = 0 (no other edge has both endpoints selected).

**Named controls (P5, C = {1, 3}):**

| graph | C covers | interchangeable | distinguishing pin |
|---|---|---|---|
| P5 | yes | yes | — |
| P5 + chord (1, 3) | yes (chord inside the cover) | yes | — |
| P5 + chord (0, 2) | no | **no** | v = 10100, o = 0 (the review's assignment) |

The same pattern holds at n = 6 … 9: a chord (1, 3) is absorbed, and a chord (0, 2) is distinguished at 1010…0, o = 0. On cycles, a chord (0, 2) is absorbed exactly when 0 ∈ C (odd n).

**Costs under signed shuffles (n = 5 … 9, 25 graphs):**

| quantity | range |
|---|---|
| A: variables / clauses | 10–20 / 17–41 |
| B: variables / clauses | 10–20 / 15–36 (B is smaller by one AND per covered edge, minus the per-owner gates) |
| encoding CPU | ≤ 0.07 ms |
| syntactic gate recovery CPU | ≤ 0.26 ms |
| pin comparison CPU | 0.8 ms (n = 5) to 37 ms (n = 9), growing as 2^{n+1} pins × propagation |
| interface comparison through the planted map | agrees with the unshuffled sweep on all 25 |
| blind output recovery | 25 / 25 |
| blind input recovery | 13 / 25 |

**The 12 blind-input misses** are exactly the graphs where a cover vertex owns a single edge (12 / 12, and in no other case). There OR(x) is a buffer h ↔ x: the clauses (¬h x)(h ¬x) are symmetric under a signed shuffle, so which of x, h is the input is not determined by the bytes. Every missed input lies in such an equivalence pair. Both choices give the same projected relation, so the interface is identifiable only modulo buffer classes.

## Reading

* **Interchangeability of Tseitin fragments reduces to equality of the circuit functions.** For the cover circuit, that is exactly "C is a vertex cover". A substitution proposed after attaching a chord is valid iff the chord has an endpoint in the cover. Otherwise the pin selecting the chord's endpoints, with o = 0, refutes it.
* **Exhaustive pin comparison is exponential in the interface** (2^{n+1}). It costs 37 ms at n = 9 here. For larger interfaces, a functional-equivalence check (e.g. a miter CNF, A and B sharing inputs with o_A ≠ o_B, checked UNSAT) is the scalable form; it is not run here.
* **Signed shuffles hide only the direction of buffer gates.** A recognizer should merge buffer equivalence classes before naming interface variables.

## Files

* Code: `experiments/claude_ac9_fragment_interfaces.py`
* Results: `experiments/results/ac9-fragment-interfaces/sweep.jsonl`, `costs.jsonl`, `run.json`
