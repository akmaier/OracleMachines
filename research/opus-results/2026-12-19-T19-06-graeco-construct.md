# T19-06 — a construction route decodes the two squares from blinded clauses and decides all 12 Graeco-Latin SAT members, orders 3–9, in ≤ 5.0 s with independently checked models (union: misses order ≥ 7; search route: order 7 k = 1 > 3,600 s)

Task (todo.md T19-06): can a construction route decide the Graeco-Latin order-7–9 SAT members (AT2 / S19-17 timeouts)?
Decode the two squares (group families), align (r + c, 2r + c) / GF(q) pairs with the givens, and check the models.

**Result: yes.**

| order | sources | route | model (verify_model, separate process) | union / search route |
|---|---|---|---|---|
| 3 | 2 | SAT, 0.01 s | accepted ×2 | decided |
| 4 (GF(4)) | 2 | SAT, 0.04 s | accepted ×2 | decided |
| 5 | 2 | SAT, 0.13–0.14 s | accepted ×2 | decided |
| **7** | 2 | **SAT, 1.03–1.08 s** | accepted ×2 | union timeout; search 34 s / > 3,600 s |
| **8 (GF(8))** | 2 | **SAT, 2.33–2.34 s** | accepted ×2 | union timeout; search > 600 s |
| **9** | 2 | **SAT, 4.95–5.02 s** | accepted ×2 | union timeout; search > 600 s |

**12 / 12 decided, 0 wrong.** Every order-7–9 member that the union and the generalised search miss now has a checked witness within the 10 s clock.

## Route (`experiments/claude_t19_06_graeco_construct.py`)

**Decoding**, in literal space only:

1. **Groups and nogoods.** AT2's exactly-one groups (6n²) and the 4-literal orthogonality nogoods.
2. **Squares.** The two connected components of the group-intersection graph.
3. **Families.** Within a square, two disjoint groups are in the same family iff they have 0 or n common neighbouring groups, never exactly 1. A union-find over that relation gives the 3 families.
4. **Cells.** The value families are those holding a group shared by a 4-clause's two A, or two B, literals; the remaining family is the cells.
5. **Cell matching.** A's cell groups are matched to B's by **co-occurrence counts** over the 4-clauses. A first version took the first consistent pairing and failed beyond n = 3.
6. **Labels.** Coordinates: cell groups meeting the same row-value or column-value group. Values: row-value groups meeting the same column-value groups.
7. **Givens:** the positive units.

**Construction.**

- **Base pair:** (r + c, 2r + c) mod n for odd n, (r ⊕ c, 2r ⊕ c) over GF(4) or GF(8).
- **Alignment:** a backtracking search over row and column bijections consistent with the givens, building injective symbol bijections for A and B on the fly. Both coordinate orientations are tried.
- **Model:** each cell's A and B literals true, the others false, checked on every clause.

Results are in `experiments/results/t19-06-graeco-construct/run.json`.

## Limits

Base pairs exist for every odd n and every prime power. Even orders other than 4 and 8 (n = 10, 12, …) need other constructions. Order 6 has no pair at all (Tarry). The alignment search assumes the givens are consistent with some isotope of the base pair. That holds here by construction; for arbitrary givens, a different orthogonal pair might be required, and the route would then decline.
