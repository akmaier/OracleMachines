# AP7 — where the union's 10 s go on Golomb m = 8, L = 33: CDCL starts at 6.8 s, after w8 and v67, with 3.2 s left for a 7.4 s job

Task (todo.md AP7): the union's clock split on AL4's m = 8, L = 33 (union timeout; V89 alone 3 s). Per-route CPU inside
v7k23's 10 s, showing where the time goes.

**Verdict: confirmed.** The union reaches its CDCL route only at 6.84 s of its 10 s clock:

| Stage | CPU |
|---|---|
| Structural gates | 0.96 s, all declining |
| w8 | declines after 1.38 s |
| v67 | uses its 4.51 s slice without a result |
| CDCL | starts at 6.84 s |

CDCL with its in-process RUP check needs about 3.0 s + 4.4 s (AM2), but only 3.2 s remain. The worker is killed at the CPU limit (exit 152, SIGXCPU).

So the miss is the plan's order and slices, not CDCL's ability. With CDCL first, or with a smaller v67 slice, this source would be decided.

## Measurement

The code is `experiments/claude_ap7_union_clock.py`. It runs the v7k23 worker directly on AL4's blinded source `bea9d044d721d4f3` and keeps every event line it prints; `AE6.call` keeps only the final one. Results are in `experiments/results/ap7-union-clock/run.json`.

| step | result | route CPU | clock at end |
|---|---|---|---|
| ordering_detect10, drop_pred_direct16, adder18 | none | 0.01 s | 0.79 s (includes start-up) |
| family_gate, hall_gate, drop_pred_direct, ordering_detect, sat_shape_gate, adder, transcript_gate | none / declined | 0.08 s | 0.91 s |
| p0, prefilter | passed / declined (P1) | 0.04 s | 0.96 s |
| **w8** | declined | **1.38 s** | 2.34 s |
| **v67** | slice expired | **4.51 s** | 6.84 s |
| **cdcl** | started, killed at 10 s | (3.2 s available) | 10.0 s (exit 152) |

## Reading

- The plan (v7k22's, as X233 set it) runs w8 for up to 1.5 s and v67 with the clock that remains, before the CDCL route.
- On structured UNSAT sources where neither w8 nor v67 succeeds, CDCL gets only the remainder.
- The same pattern most likely explains AP8's Costas misses (V89 + check in 3.2–3.7 s) and AM2's Golomb misses. Those were not traced step by step here.

## Conclusion

AP7 is **confirmed**. On Golomb m = 8, L = 33 the union spends about 6.8 s on gates, w8 and v67 before CDCL starts. The CDCL route, which would finish with a checked proof in about 7.4 s on its own, then runs out of clock.

A CDCL-first variant for this source shape, as X257 did for random 3-CNF, would turn the miss into a decision.
