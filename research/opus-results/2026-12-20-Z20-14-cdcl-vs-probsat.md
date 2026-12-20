# Z20-14 — the early CDCL slice slows no SAT source that probsat or v67 decided: 0 losses and at most +0.22 s across 198 paired calls (AQ6 under v7k44 and v7k47, AS5 under v7k46); CDCL is faster by a median of 0.4–1.0 s

Task (todo.md Z20-14): does v7k44's early CDCL slice cost any SAT source that probsat used to decide faster (Y20-01: probsat's 24 AQ6 decisions now go to cdcl)? Report a per-source CPU comparison on AQ6 / AS5 SAT sources.

## Method (no new run; analysis of committed paired runs)

- **Calls compared.** Every paired call in which v7k23 certified through `probsat` or `v67` (its SAT local-search routes). Each is compared with the other arm's verdict, route and CPU in the same call pair.
- **Runs analysed:**
  - Y20-01 (v7k44, AQ6): `experiments/results/y20-01-v7k44/aq6/run.jsonl`.
  - Z20-02 (v7k47, AQ6): `experiments/results/z20-02-v7k47/aq6/run.jsonl`.
  - Z20-01 (v7k46 = v7k42 gates + v7k44, AS5): `experiments/results/z20-01-v7k46/as5/run.jsonl`.

## Results

| Run | v7k23 probsat / v67 calls | Lost | Slower by > 1 s | CPU change (median / max / min) | New route |
|---|---|---|---|---|---|
| v7k44, AQ6 | 49 | 0 | 0 | −0.38 / **+0.07** / −6.28 s | cdcl 49 |
| v7k47, AQ6 | 50 | 0 | 0 | −0.37 / **+0.12** / −7.01 s | cdcl 50 |
| v7k46, AS5 | 99 | 0 | 0 | −0.97 / **+0.22** / — | cdcl 83, latin 8, golomb 4, mycielski 2, nonogram 2 |

- On AS5 the sources come from AD4 (34), AK11 (16), AR4 (16), AI4 (10), AH4 (6), AL4 (6), AO4 (5) and a few others.
- The largest increase in any call is 0.22 s.
- The largest new CPU on AQ6 is 6.4–6.8 s, well inside the 10 s clock.

**Reading.** On these panels every SAT source that the local-search routes decided is found by the CDCL slice at least as quickly: probsat / v67 came after w8's 1.5 s slice in v7k23's plan, and CDCL now runs first. On AS5 a further 16 of those sources are taken earlier by v7k42's gates. The early CDCL slice therefore costs nothing on the SAT side of these panels. Its only measured cost is on the UNSAT side (Langford's w8-only members, Y20-01 / Z20-01), which Z20-02's w8-first plan addresses.

**Answer: no.** 0 of 198 paired calls is lost or slowed by more than 0.22 s; the median call is faster by 0.4–1.0 s.
