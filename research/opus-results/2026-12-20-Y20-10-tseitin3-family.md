# Y20-10 — generated Z₃ Tseitin formulas (W20-03's structure) are decided by the union's transcript_onehot3 up to 640 vertices: 10 / 10 certified, CPU growing linearly from 0.98 s (40 vertices) to 5.94 s (640). No miss; the clock edge projects to about 1,100–1,200 vertices

Task (todo.md Y20-10): which W6 sources does the union decide by transcript_onehot3 / transcript_modq (W20-03: 03281), and how does the Z₃ Tseitin family scale (generated d-regular graphs, 80–640 vertices)? Report the panel list, generated sources (manifest first), union CPU per size, and the first miss.

## Generator and panel (`experiments/claude_y20_10_tseitin3_family.py`, frozen with the manifest before evaluation in `686a1d519`)

**Construction**, seeded per (n, seed), following W20-03's analysis of 03281:

1. A random 4-regular simple connected graph (configuration model).
2. Per edge, a one-hot group of three variables: at-least-one plus pairwise exclusions.
3. A random orientation, and per-vertex charges summing to 1 (mod 3), which makes every instance UNSAT.
4. Per vertex, the 54 clauses forbidding the value tuples with the wrong signed sum.
5. "Renamed" as in W6: random polarity flips and a variable permutation. Then blinded as AC17 (seed `y20-10:blind:`).

**Check against W6.** At n = 80 the clause profile equals 03281's exactly: 4,960 clauses, of which 4,320 / 480 / 160 have length 4 / 2 / 3.

**Panel.** n = 40, 80, 160, 320 and 640, with two seeds each. Load was about 33.

## Results (v7k23, one `AE6.call` each, v11 replay)

| n (vertices) | clauses | route | CPU (seed 0 / 1) | replay |
|---|---|---|---|---|
| 40 | 2,480 | transcript_onehot3 | 0.98 / 1.01 s | cert:ok ×2 |
| 80 | 4,960 | transcript_onehot3 | 1.27 / 1.29 s | cert:ok ×2 |
| 160 | 9,920 | transcript_onehot3 | 1.91 / 1.93 s | cert:ok ×2 |
| 320 | 19,840 | transcript_onehot3 | 3.30 / 3.25 s | cert:ok ×2 |
| 640 | 39,680 | transcript_onehot3 | 5.94 / 5.94 s | cert:ok ×2 |

**10 / 10 decided, 0 wrong, no miss.** CPU is close to linear: about 0.75 s plus 8 ms per vertex. Extrapolated, the 10 s clock is reached at about 1,100–1,200 vertices at load about 33.

**In W6** (from Y20-18's run on the 200-source C7 sample), the transcript routes decided four sources:

| Source | Lineage | Route | CPU |
|---|---|---|---|
| 03259 | `tseitin3_d4_10` | transcript_onehot3 | 0.70 s |
| 03281 | `tseitin3_d4_renamed_80` | transcript_onehot3 | 1.15 s |
| 02253 | `tseitin_d6_split_20` | transcript_parity | 0.71 s |
| 02160 | `tseitin_60_0` | transcript_parity | 0.67 s |

The tseitin3 lineage goes to the mod-3 route, and the GF(2) Tseitin lineage to the parity route.

**Answer.** The union's `transcript_onehot3` route recognises and certifies generated Z₃ Tseitin formulas through renaming and blinding, linearly in size, up to at least 640 vertices. The family's first miss lies beyond the panel, at about 1,100+ vertices by extrapolation.

Results: `experiments/results/y20-10-tseitin3-family/` (`manifest.json`, `eval.json`).
