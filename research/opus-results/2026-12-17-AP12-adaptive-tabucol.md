# AP12 — an adaptive TabuCol budget halves the slowest decline (0.23 → 0.12 s) with identical decisions; one decline is still just over 0.1 s

Task (todo.md AP12, an AO9 follow-up): an adaptive TabuCol budget (stop after 300 non-improving iterations) keeps all 220
decisions and brings every decline under 0.1 s.

**Verdict: partly confirmed.**

| Measure | AO9 | AP12 |
|---|---|---|
| Decisions | 163 | 163, **identical on 220 / 220 sources** (by position) |
| Slowest decline | 0.226 s | **0.117 s** |
| Declines over 0.1 s | 1 | still 1, just over at 0.117 s; load average about 24–27 |

## Change (`experiments/claude_ap12_adaptive_tabucol.py`)

TabuCol now stops after 300 consecutive iterations without lowering the best conflict count, capped at 3,000 iterations in all (AO9 always ran up to 3,000). Everything else is AO9's: the shape test, the route order and the 10 s slices.

On SAT colourings TabuCol improves quickly, so all 18 of its decisions are kept. On UNSAT colourings, where it can never reach 0 conflicts, it now gives up early.

## Results

Results are in `experiments/results/ap12-adaptive-tabucol/` (`run.json`, `run.jsonl`), compared by position with AO9's run.

| | AO9 | AP12 |
|---|---|---|
| decisions | 163 | 163 (220 / 220 identical) |
| declines | 57 | 57 |
| slowest decline | 0.226 s | 0.117 s |
| declines > 0.1 s | 1 | 1 |

The remaining slow decline is again a colouring-class source, where the colouring routes' structure recovery and clique search cost about 0.1 s.

## Conclusion

AP12 is **partly confirmed**. The adaptive budget keeps every decision and halves the worst decline, but one decline stays just over 0.1 s (0.117 s under load about 25).

The rest of the cost is not TabuCol. A smaller patience, or caching the recovered structure across the colouring routes so each route does not rebuild it, would close it.
