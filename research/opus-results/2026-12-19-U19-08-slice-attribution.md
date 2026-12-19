# U19-08 — none of T19-16's v7k31 gains is due to the 6 s slice: v7k27 (4 s slices) decides all 10 changed sources in 3 / 3 runs, by the same routes and at the same CPU

Task (todo.md U19-08): which of T19-16's v7k31 gains are due only to the 6 s slice, i.e. absent from v7k27 (AT6) at the same load?

**Method** (`experiments/claude_u19_08_slice_attribution.py`, frozen before the run):

- Sources: T19-16's 9 stable gains and 1 unstable source, using AR6's bytes.
- Arms: v7k31 (6 s CDCL-first slices) and v7k27 (4 s slices), 3 calls each per source, with alternating order and v11 replay.
- Classification: **slice** if v7k31 decides in at least 2 / 3 runs and v7k27 in at most 1 / 3; **v7k27** if both decide in at least 2 / 3; otherwise **load-dependent**.

Load was about 12–14.

| source | v7k31 | v7k27 | route (both arms) | CPU, v7k31 / v7k27 |
|---|---|---|---|---|
| AK12 249f8ce6 | 3 / 3 | 3 / 3 | cdcl_first | 1.4–1.6 / 1.3–1.5 s |
| AM10 6301aba1 | 3 / 3 | 3 / 3 | cdcl_first | 4.6–4.8 / 4.6–4.7 s |
| AN11 d304bd01 | 3 / 3 | 3 / 3 | cdcl_first | 3.6–3.7 / 3.5–3.7 s |
| AO11 52cb6948, 7b734059, 96c93de7, b895f131 | 3 / 3 | 3 / 3 | cdcl_first | 2.3–4.4 s, equal |
| AP4 b742c872, c1396024 | 3 / 3 | 3 / 3 | up_front | 3.3–3.6 s, equal |
| AH4 f4e49c63 (unstable in T19-16) | 3 / 3 | 3 / 3 | v67 | 5.1–5.3 / 5.1–5.2 s |

**Attribution: all 10 are v7k27's own gains; 0 come from the 6 s slice and 0 are load-dependent.**

- Every CDCL-first decision finishes within 4.8 s, inside v7k27's 4 s slice plus its fall-through steps.
- The AP4 pair is decided by the unit-propagation front check, which v7k27 already has.
- T19-16 measured against v7k23, so its gains were v7k27's improvements, not the longer slice.
- The two sources the 6 s slice was meant to reach, AL4 m = 8 and AM4, stay out of reach (T19-16), so lengthening the slice buys nothing measurable here.

Results are in `experiments/results/u19-08-slice-attribution/run.json`, with per-call load, CPU, route and replay.
