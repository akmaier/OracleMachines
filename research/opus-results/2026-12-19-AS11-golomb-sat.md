# AS11 — Golomb SAT: the frozen union misses m = 11, L = 72 (3 × timeout); branch and bound finds an optimal 12-mark ruler (L = 85) in 76.5 s with a checked model

Task (todo.md AS11, an AO7 follow-up):

1. Golomb m = 11, L = 72 (SAT) through the frozen union: does it find the ruler within 10 s?
2. m = 12, L = 85 (SAT) by AM3's branch and bound within 600 s, with a checked model.

**Verdict: (1) no, (2) yes.**

1. **m = 11 through the union.** v7k23 times out in all 3 calls on the blinded m = 11, L = 72 source (73,481 clauses). AO7's branch and bound finds the same ruler in 1.4 s, so this is a union miss on an easy SAT instance. The union has no Golomb route, and its generic SAT routes do not find the ruler within the clock.
2. **m = 12 by branch and bound.** AM3 finds {0, 2, 6, 24, 29, 40, 43, 55, 68, 75, 76, 85} in 76.5 s (7,950,732 nodes). Written as a model of AL4's `golomb(12, 85)` (117,658 clauses), it satisfies every clause. 85 is the known optimal length for 12 marks.

## Protocol (`experiments/claude_as11_golomb_sat.py`)

**Part 1.**

- AL4's `golomb(11, 72)`, blinded with seed `as11:blind:<canonical hash>`.
- Three `AE6.call`s of v7k23, one 10 s clock each, with v11 replay for certified results (none).

**Part 2.**

- `AM3.search(12, 85)` in a 600 s slice.
- The model is built with `AM3.model` and checked on every clause of `AL4.golomb(12, 85)`.

Results are in `experiments/results/as11-golomb-sat/run.json`. Load average was about 23–25.

## Conclusion

AS11 shows that Golomb SAT members are far easier for a dedicated search than for the union: m = 11 in 1.4 s by branch and bound versus a 10 s union timeout. Optimal rulers up to 12 marks are found by AM3 within the 600 s budget.

A Golomb route would need two things:

- decoding of AL4's difference encoding;
- AM3's search, or a known optimal ruler table.

With those, the union could decide these SAT members.
