# AN1 — the Eulerian parity certificate refutes graceful labellings of every even-degree graph with q ≡ 1, 2 (mod 4): 12 / 12 graphs accepted by v13; the size formula is exact for cycles and an upper bound otherwise

Task (todo.md AN1, an all-size proof): AM10's Eulerian parity certificate refutes a graceful labelling of every graph
whose vertices all have even degree and whose edge count q satisfies q ≡ 1, 2 (mod 4) (Rosa's condition). It should have
a closed-form size in (n, q), with AL1's cycle certificate as a special case, and be checked on cycles, K5, K7 and 6 further
Eulerian graphs.

**Verdict: confirmed.**

- **All 12 accepted.** On cycles C5, C6, C9, C10; K5, K7; friendship graphs F2, F3, F6, F7; and two cycles sharing a vertex (C5·C4, C7·C3), v13 accepts every certificate.
- **The size formula.** The edge, row, column and close parts equal the formula exactly on all 12. The grid part equals it on cycles and is at most 1.7 % below it on the others. So the formula is exact for cycles and an upper bound in general.
- **The Euler part** is the only graph-dependent term. It is small (42–689 lines), bounded by one XOR fact per edge of width |T_k| + 1, where T_k is the set of vertices with odd degree after k edges.

## Why it works for every such graph

AM10's construction (`parity_certificate`) builds these pieces:

1. **Per edge e = (u, v):** the fact Q(e) ⊕ P(u) ⊕ P(v) = 0. P(v) is v's label parity and Q(e) is e's label parity. This uses AL1's helper lemmas, which only touch e's own channel, AMO and injectivity clauses.
2. **Euler accumulation over the edges in any order:** S_k = Q(e₀) ⊕ … ⊕ Q(e_(k−1)), with the fact S_k ⊕ XOR of P(v) over v ∈ T_k = 0. When every degree is even, T_q is empty, so S_q = 0.
3. **Double count** (rows, columns, grid): S_q = m mod 2, where m = ⌈q/2⌉ is the number of odd labels in 1..q. This uses only exactly-one per edge and per label, so it is the same for every graph with q edges.
4. **Contradiction** when m is odd, i.e. q ≡ 1, 2 (mod 4). That is Rosa's condition: 1 + … + q is odd.

Nothing besides step 2 depends on the graph. Step 2 needs only even degrees. A cycle is the case T_k = {first vertex, current vertex}, which is AL1's construction.

## Size

Labels run over 0..q, with m = ⌈q/2⌉. The formulas are AL1's with n replaced by q:

| part | lines | matches |
|---|---|---|
| edge | q(m(q + 5) + 4) | 12 / 12 exactly |
| rows | q(2 + m(m−1)/2 + 4(m−1)) | 12 / 12 |
| columns | m(4 + q(q−1)/2 + 4(q−1)) | 12 / 12 |
| grid | ≤ 48(q−1)(m−1) − 14(m−1) + 6(q−1) + 2 | equal on cycles. Below by 18 lines per grid step that is RUP without a split: K5 −18, K7 −36, F6 −90, F7 −108, … |
| close | 2 | 12 / 12 |
| euler | graph- and order-dependent: one fact of width ≤ max \|T_k\| + 1 per edge | 42–689 lines |

The total is Θ(q³) lines.

## Results

Results are in `experiments/results/an1-euler-parity/run.json`, from `experiments/claude_an1_euler_parity.py`. Load average was about 24.

| graph | n | q | max \|T_k\| | defs | lines | euler lines | build + check | v13 |
|---|---|---|---|---|---|---|---|---|
| C5 / C6 | 5 / 6 | 5 / 6 | 2 | 137 / 168 | 752 / 958 | 43 / 55 | ≤ 0.14 s | ok |
| C9 / C10 | 9 / 10 | 9 / 10 | 2 | 447 / 500 | 2,901 / 3,328 | 91 / 103 | ≤ 0.62 s | ok |
| K5 | 5 | 10 | 4 | 495 | 3,353 | 146 | 0.65 s | ok |
| K7 | 7 | 21 | 6 | 2,419 | 21,598 | 689 | 6.7 s | ok |
| F2 / F3 | 5 / 7 | 6 / 9 | 2 | 167 / 445 | 927 / 2,839 | 42 / 65 | ≤ 0.5 s | ok |
| F6 / F7 | 13 / 15 | 18 / 21 | 2 | 1,687 / 2,427 | 13,649 / 20,994 | 134 / 157 | 3.7 / 6.6 s | ok |
| C5·C4 / C7·C3 | 8 / 9 | 9 / 10 | 2 | 446 / 499 | 2,870 / 3,297 | 78 / 90 | ≤ 0.55 s | ok |

## Conclusion

AN1 is **confirmed**. Rosa's parity argument, as AM10's Eulerian certificate, refutes a graceful labelling of every graph with all degrees even and q ≡ 1, 2 (mod 4). All 12 test graphs (cycles, complete graphs, friendship graphs, joined cycles) are accepted by v13.

The size is Θ(q³). It is given exactly by AL1's formula with n → q, except for the small graph-dependent Euler term, plus grid savings on non-cycles, where the formula is an upper bound.
