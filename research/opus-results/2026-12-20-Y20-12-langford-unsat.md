# Y20-12 — Langford's UNSAT side is not a CDCL clock margin: V89 alone times out at 60 s on n = 33, 34, 37 and 38, including n = 33, which the union's w8 decides in 4.66 s. The UNSAT misses depend on w8's speed under load

Task (todo.md Y20-12): is Langford's UNSAT side also a clock margin? Does V89 alone refute n = 34, 37, 38 within 60 s, as W20-12 showed for SAT? Report V89 CPU and proof lines per n, RUP-checked.

## Method (`experiments/claude_y20_12_langford_unsat.py`, frozen before the run in `01ca32d51`)

This is W20-12's module with only the n set, OUT and the UNSAT check changed. It runs on V20-20's frozen blinded sources n = 33, 34, 37 and 38, all UNSAT (n ≡ 1, 2 mod 4):

- V89 alone in a 60 s CPU slice, each source in its own process;
- UNSAT proofs to be checked by `verify_rup_array`.

Load was 26–27.

## Results

| n | Clauses | V89 alone (60 s) | v7k23 (V20-20 / V20-21) |
|---|---|---|---|
| 33 | 116,197 | **timeout** (60.7 s) | w8, **4.66 s**, cert:ok |
| 34 | 127,385 | **timeout** | timeout |
| 37 | 165,209 | **timeout** | timeout |
| 38 | 179,307 | **timeout** | timeout |

**Reading.** Langford pairs are unsatisfiable for n ≡ 1, 2 (mod 4) by a parity (counting) argument. Resolution-based CDCL does not find that argument at these sizes, so even n = 33, which the union decides in 4.66 s, defeats V89 for 60 s.

- **On the UNSAT side** the union depends entirely on w8, its parity / exactly-one route. V20-21's first miss at n = 34 is about w8's own CPU growing with the encoding under load. U19-18's trend: 1.7–2.7 s up to n = 30 at load ≈ 10, 4.66 s at n = 33 at load ≈ 20.
- **On the SAT side** (W20-12), V89 finds models in under a second and the misses are the earlier stages' overhead.

The two sides need opposite fixes: the SAT side needs CDCL moved earlier, and the UNSAT side needs a faster w8, or w8 run before the other slices on Langford-shaped sources.

**Answer: no.** V89 alone refutes none of n = 33, 34, 37 and 38 within 60 s. Langford's UNSAT side is decided only by the union's structural parity route (w8), and its misses are that route's cost, not a CDCL clock margin. W20-11's low-load repeat of n = 34 would show how much of that cost is load.

Results: `experiments/results/y20-12-langford-unsat/run.json`.
