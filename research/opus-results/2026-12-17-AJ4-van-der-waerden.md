# AJ4 — van der Waerden continued: the union decides W(3,7) at both sizes, first miss W(4,6)

Task (todo.md AJ4): for the next known van der Waerden numbers, W(3,7) = 46, W(4,6) = 73 and W(5,5) = 178, the frozen
union decides n = W − 1 (SAT) and n = W (UNSAT) up to a first miss. Protocol frozen first.

**Result:** the union decides 2 of 6 blinded sources, both replayed by v11, none wrong.

- **W(3, 7):** n = 45 SAT by probsat in 0.65 s; n = 46 UNSAT by v67 in 2.72 s.
- **First miss, for both truths, at W(4, 6):** n = 72 SAT and n = 73 UNSAT both time out at 10 s.
- **W(5, 5):** both n = 177 and n = 178 also time out.

This extends AI4, which decided all 12 sources up to W(4, 5) = 55.

## Protocol (frozen at `bb51e3376`, before the union run)

- **Formulas.** AI4's `vdw(a, b; n)`, imported unchanged: colour 1 … n with two colours, with one clause per a-term progression forbidding it all in colour 1 and one per b-term progression forbidding it all in colour 2.
- **Truth** from the known numbers: SAT iff n < W(a, b).
- **Instances:** n = W − 1 and n = W for each of the three pairs, 6 sources in all.
- **Blinding:** as AC17, with seed `aj4:blind:` + canonical hash. AG6's uniqueness check passed. The manifest (`ee46e091…`) was committed before evaluation.
- **Arm:** v7k23 (`experiments.claude_x257_cdcl_first`) with one 10 s CPU clock per source, and v11 replay.

## Result

Results are in `experiments/results/aj4-van-der-waerden/` (`eval.json` `4c05b321…`, `eval.jsonl`).

| (a, b) | n | truth | clauses | v7k23 | route | CPU | replay |
|---|---|---|---|---|---|---|---|
| (3, 7) | 45 | SAT | 631 | certified | probsat | 0.65 s | model ok |
| (3, 7) | 46 | UNSAT | 660 | certified | v67 | 2.72 s | cert ok |
| **(4, 6)** | **72** | **SAT** | 1,311 | **timeout** | — | 10.0 s | — |
| **(4, 6)** | **73** | **UNSAT** | 1,349 | **timeout** | — | 10.0 s | — |
| (5, 5) | 177 | SAT | 7,656 | timeout | — | 10.0 s | — |
| (5, 5) | 178 | UNSAT | 7,744 | timeout | — | 10.0 s | — |

**First miss.** SAT at (4, 6; 72); UNSAT at (4, 6; 73).

**Load caveat.** The load average was about 18–19 from other host processes (AI4 ran at about 5). So the union's 10 s clock is CPU time, but cache and memory contention are higher than in AI4. W(3, 7)'s UNSAT member needed 2.7 s against AI4's maximum of 4.3 s at W(4, 5). The two (4, 6) misses are not near the clock edge in any known measurement, but a quiet-host repeat would settle it.

**Context.**

- **W(4, 6) = 73** was established by a large SAT computation (Kouril 2012). Its n = 72 colouring is a single structured certificate that local search does not find easily, and the n = 73 refutation is far beyond 10 s for any CDCL.
- **W(5, 5) = 178** took months of distributed computation to settle.

The first miss is therefore exactly where the family leaves the range of generic search.

## Conclusion

The frozen union stays complete on two-colour van der Waerden formulas through W(3, 7) = 46, so 14 of AI4 + AJ4's 18 sources are decided. It first misses at W(4, 6), on both the SAT colouring at n = 72 and the UNSAT n = 73, and it misses W(5, 5).

Only structure could reach further: the known extremal colourings for SAT, or symmetry and cube-and-conquer for UNSAT. Nothing in the union recognises it.
