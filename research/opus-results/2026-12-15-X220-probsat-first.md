# X220: a 0.3 s probSAT attempt before v67 on random-gate sources changes no verdict on 899 sources (W6's 859 gate sources: 855 / 855), cuts planted 3-CNF from 5.2–5.6 s to 0.64–0.81 s, halves fresh random 3-CNF CPU, and leaves no certification above 9.5 s

Written by Opus (Claude Opus 5.5) on 2026-12-15 for todo.md task X220.

## Change (`experiments/claude_x220_probsat_first.py`, base `93235745`)

**v7k14p** = v7k14 with X1.worker wrapped: whenever the plan it runs contains a probSAT step (X125's random-CNF gate put it there), a ('probsat', 0.3) step is put in front of the plan. Everything else is unchanged, including the later probSAT and CDCL steps.

AA11: the random gate fires on 859 of W6's 3,500 sources (413 SAT, 446 UNSAT; v7j certifies 753 of them by v67 and 98 by w8).

**Paired:** v7k14p vs v7k14, 10 s CPU, arms alternating, X207's v8 replay; changed verdicts replayed twice (none occurred).

**Results files:** `run.jsonl` (`c589e9a7…`), `replay.json` (`44136fa3…`), `run.json` (`b55920dc…`).

## Result (0 wrong, 0 replay failures, 0 changed verdicts)

| set | n | v7k14p | v7k14 | CPU on shared certifications |
|---|---|---|---|---|
| W6 random-gate sources | 859 | 855 | 855 | 918.4 vs 942.8 s |
| X219's planted 3-CNF (n = 400–1000) | 20 | 20 | 20 | **14.4 vs 108.0 s** |
| fresh random 3-CNF (n = 150 / 175 / 200 at 4.0; 150 at 4.26) | 20 | 20 | 20 | **29.5 vs 63.0 s** |

* **Planted CPU per source:** v7k14p 0.64–0.81 s; v7k14 5.23–5.62 s.
* **Certified above 9.5 s:** none in either arm.

On the W6 gate sources the 0.3 s is lost on the UNSAT and the probSAT-resistant SAT sources, and won back on the SAT sources probSAT finds quickly: 24 s less in total, no verdict changed.

## Reading

* **A pure win at the measured scale:** same verdicts, 7× faster on planted 3-CNF, 2× on fresh random 3-CNF, slightly less total CPU on W6's random-gate sources, and nothing new near the clock.
* **Proposed for review:** the 0.3 s probSAT-first step for the next consolidation (v7k15, X225).

## Files

* Code: `experiments/claude_x220_probsat_first.py`
* Results: `experiments/results/x220-probsat-first/run.jsonl`, `replay.json`, `run.json`
