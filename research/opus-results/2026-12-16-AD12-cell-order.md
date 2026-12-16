# AD12 (claim falsified): Reordering AC16's cells by measured membership cost saves at most 12.3 % of membership CPU, short of the claimed ≥ 30 %, and changes the cell of 4–8 overlapping sources. With 92 % of sources in the remainder, every order evaluates every test on them, so the order cannot save much

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AD12.

## Method (`experiments/claude_ad12_cell_order.py`)

**Replaying AC16.** AC16 ran every membership test on every source (3,576 sources: W6, AB3, AC4), recording verdict and CPU. Any order can therefore be replayed exactly from those measurements:
* a source's cell is its first accepting test;
* its membership cost is the CPU of the tests up to and including that one, or of all tests if none accepts.

CPU values are AC16's, taken at host load ≈ 19.

**Orders compared** (C0, the trivial cell, stays first):

| order | definition |
|---|---|
| hand | AC16's C1 < … < C6 |
| cost | ascending median membership CPU |
| cost_total | ascending total membership CPU |
| best | the minimum over all 720 orders of C1 … C6 |

**Results file:** `run.json` `d715058b…`.

## Result

**Per-test membership CPU over all sources:**

| test | median | total |
|---|---|---|
| C1 table guard | 0.4 ms | 17.1 s |
| C2 adder guard | 0.4 ms | 19.0 s |
| C3 ordering | 0.7 ms | 31.7 s |
| C4 blind adder | 0.1 ms | 42.9 s |
| C5 AC4 mixed | 0.1 ms | 77.7 s |
| C6 capacity | 2.7 ms | 126.5 s |

**Orders:**

| order | sequence | total membership CPU | saving vs hand | sources whose cell changes |
|---|---|---|---|---|
| hand | C0 C1 C2 C3 C4 C5 C6 | 265.6 s | — | — |
| cost (median) | C0 C4 C5 C1 C2 C3 C6 | 265.6 s | 0.0 % | 8 (C1 → C5: 4, C2 → C4: 4) |
| cost_total | C0 C1 C2 C3 C4 C5 C6 (= hand) | 265.6 s | 0.0 % | 0 |
| **best of 720** | C0 C6 C4 C3 C1 C5 C2 | 233.0 s | **12.3 %** | 4 (C2 → C4) |

* **Saving.** The ≥ 30 % claim is false.
  * 3,243 of 3,576 sources lie in the remainder and pay for every test in every order.
  * The best order gains only by putting C6 first. C6 accepts W6's 250 capacity-structure sources, which then skip C1–C5.
* **Changed cells.** "No decision changes" holds only in the sense that the answer stays the same; the route changes.
  * The affected sources are AC4's canonical all-table and all-adder chains, which satisfy two predicates (AC16's overlaps C1 & C5, C2 & C4).
  * The cells' decisions are all certificate-checked and agree on these sources (AC4 / AC16 decided them both ways), so no SAT / UNSAT answer changes.
  * The route does change, for example from the exact guard (C2, O(B log B)) to the probing recoverer (C4, parameterized). That is a cost and explanation change, not a correctness change.

## Reading

* **Cell order is not where membership cost goes.** It goes on the remainder, which pays for every test.
* **To cut it, make the tests cheaper or give them shared gates,** for example AD6's guards, or one parse and index shared by all tests (AC5 / AD7).
* **Keep the hand order when one route is preferred.** It puts exact guards before probing recoverers, so overlapping sources get the cheaper uniform-poly route.

## Files

* Code: `experiments/claude_ad12_cell_order.py`
* Results: `experiments/results/ad12-cell-order/run.json`
