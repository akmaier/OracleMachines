# AQ6 — CDCL before w8 / v67 (simulated): +11 decisions on the recorded panels, −1 (graceful C15), 0 wrong

Task (todo.md AQ6): AP7's diagnosis as a union variant. When every structural gate declines, run CDCL with its check
before w8 / v67. On today's panels it should decide AL4 m = 8 / L = 33 and AO11's n = 14 / 15 prefix members, and lose no
union decision.

**Verdict: partly confirmed (simulation).**

| | Count |
|---|---|
| Recorded union decisions | 102 of 134 sources |
| CDCL-first variant | **112**: 11 gains, 1 loss |
| Wrong | 0 |

**Gains:**

| Family | Gains | Members |
|---|---|---|
| AL4 Golomb | 1 | m = 8 / L = 33 |
| AO11 Costas | 3 | n = 14 plain and prefix, n = 15 prefix |
| AP4 nonograms | 4 | all 15 × 15 |
| AM4 knight's tours | 1 | — |
| AM10 graceful K_n | 1 | — |
| AN11 magic squares | 1 | — |

**The loss:** AK12's C15 (SAT). The union had decided it by v67 at 7.22 s, which no longer fits after a 6 s CDCL slice. So "loses no union decision" fails by one.

**This is a simulation, not a frozen union variant.** The variant's decision is CDCL's when V89 plus its check decides within 6 s. Otherwise the union's recorded decision counts only if its recorded CPU is at most 4 s. The union's clock is internal to its worker, so it was not re-run with 4 s.

## Protocol (`experiments/claude_aq6_cdcl_first.py`)

**Sources:** AN8's 220 plus AO4, AO11, AP4 and AN11, regenerated. The comparison uses the 134 sources with a recorded union; AD4 / AK2 have none.

**CDCL slice:** V89 for 6 s CPU. A SAT model is checked by clause evaluation; an UNSAT proof by `verify_rup_array`.

Results are in `experiments/results/aq6-cdcl-first/` (`run.json`, `run.jsonl`). Load average was about 23–24.

| family | sources | union | variant | gain | loss |
|---|---|---|---|---|---|
| AL4 | 10 | 7 | 8 | 1 | 0 |
| AO11 | 8 | 3 | 6 | 3 | 0 |
| AP4 | 12 | 8 | 12 | 4 | 0 |
| AM4, AM10, AN11 | 14 | 7 | 10 | 3 | 0 |
| AK12 | 12 | 7 | 6 | 0 | **1** (C15) |
| AH4, AI4, AJ4, AK4, AK11, AN4, AO4 | 78 | 70 | 70 | 0 | 0 |

## Conclusion

AQ6 is **partly confirmed**. Moving CDCL, with its check, ahead of w8 / v67 would turn 11 of today's union misses into decisions, including exactly the cases AP7, AP8 and AQ2 diagnosed, at the cost of one SAT member whose v67 search needed 7.2 s.

The trade-off suggests a smaller CDCL-first slice, say 4 s, which still covers the diagnosed cases at 2–4 s. A frozen union variant would then be needed to confirm without simulation.
