# AO9 — a clause-shape test in front of the portfolio: identical decisions on all 220 sources; one decline still at 0.23 s (> 0.1 s)

Task (todo.md AO9, an AN8 follow-up): ordering the portfolio by a cheap clause-shape test (width histogram, unit count)
before any route keeps every decline under 0.1 s on all 220 sources, with the same decisions.

**Verdict: partly confirmed.**

| Measure | Result |
|---|---|
| Decisions | **identical to AN8's on 220 / 220 sources** (163 decisions) |
| Declines over 0.1 s | 1 of 57: AK4 queens source `c83fedb2006f6801` at 0.226 s |
| Slowest decline | 0.34 s → 0.23 s |
| AM4 n = 7 (0.34 s in AN8) | now skipped by the shape test |

The remaining slow decline is a colouring source the shape test correctly sends to the colouring routes. Its time goes to their structure recovery and TabuCol's 3,000 iterations, not to routes of the wrong family.

## Shape test (`experiments/claude_ao9_shape_portfolio.py`)

It uses only the width histogram and the unit count.

| class | test | routes |
|---|---|---|
| xor | unit clauses present, at most one width class above 3 | linear |
| graceful | no units; widths n + 1 (n clauses) and n (2n clauses) | parity, graceful SAT |
| colouring | no units; every clause binary except at most one width class | Mycielski, clique, TabuCol |
| other | anything else | none |

The first version mis-sent 3-colour colourings to "other". It was fixed before any result was used (commit "AO9: shape test fixed before any result").

**Classification of the 220 sources:**

- AD4 / AK2 / AL4 → xor;
- AH4 / AK4 / AK11 → colouring;
- AK12 → graceful;
- the rest mostly other, except that a few vdW, Costas and knight's-tour sources fall into xor or colouring by their widths (e.g. AN4's prefix variants, which have unit clauses).

The routes then decline those quickly.

## Results

Results are in `experiments/results/ao9-shape-portfolio/` (`run.json`, `run.jsonl`). Load average was about 22.

**Comparison with AN8.** The summary's first "equal" count (160) came from a keyed comparison in which AD4's and AK2's 120 nameless rows collided. Recomputed by position (both runs keep the same source order), it is 220 / 220, and `run.json` records the corrected value with a note.

| | AN8 | AO9 |
|---|---|---|
| decisions | 163 | 163 (220 / 220 identical) |
| declines | 57 | 57 |
| max decline CPU | 0.34 s | 0.226 s |
| declines > 0.1 s | (several) | 1 |

## Conclusion

AO9 is **partly confirmed**:

- **Confirmed:** the shape test keeps every decision of AN8's portfolio, and removes the slow declines caused by routes running on foreign families.
- **Not met:** "every decline under 0.1 s". One queens colouring source still costs 0.23 s inside its own routes. A cheaper colouring test, or a smaller TabuCol budget on UNSAT-looking sources, would be needed.
