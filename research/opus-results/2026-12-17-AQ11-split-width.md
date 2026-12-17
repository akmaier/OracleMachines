# AQ11 — Golomb m = 10 / L = 54: splitting on 8 positions instead of 6 lowers the total from 361 s to 245 s

Task (todo.md AQ11, an AP2 follow-up): the per-case CPU distribution of Golomb m = 10 / L = 54 under the x₁..x₆ split,
and whether splitting on 8 positions (256 cases) lowers the total.

**Verdict: confirmed.** The 8-position split refutes all 256 cases in 244.5 s of CPU, against 360.7 s for AP2's 64 cases. The hardest single case drops from 218 s to 98 s.

## Distributions

Results are in `experiments/results/aq11-split-width/run.json`, from `experiments/claude_aq11_split_width.py`.

| split | cases | total | max | median | cases > 10 s | cases < 1 s | 5 largest |
|---|---|---|---|---|---|---|---|
| x₁..x₆ (AP2) | 64 | 360.7 s | 218.0 s | — | 7 | 45 | 20.9, 21.4, 21.6, …, 218.0 s |
| x₁..x₈ | 256 | **244.5 s** | **97.6 s** | 0.08 s | 8 | 230 | 12.3, 13.5, 14.7, 15.3, 97.6 s |

**Shape.**

- In both splits almost all cases are trivial: one or two early marks already repeat a difference, so the case is refuted at once.
- The cost sits in a handful of sparse-prefix cases. The two extra split positions break the 218 s case into smaller ones, the largest now 98 s.
- The certificate would grow: four times as many cases, and v3's check re-normalizes the source for each (AP2: 1,092 s for 64 cases). So the solve-time gain may be eaten by the check unless a cheaper check is used.

Load average was about 23–24.

## Conclusion

AQ11 is **confirmed**. Widening the split from 6 to 8 positions lowers the solve CPU by about a third (361 → 245 s) and more than halves the hardest case. With v3's per-case checking cost, the narrower split stays preferable for the certificate as a whole.
