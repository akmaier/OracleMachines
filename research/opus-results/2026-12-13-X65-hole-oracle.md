# X65: a per-hole unit-propagation oracle answers adder pair-first queries without CDCL (16 / 20 at n = 96 vs 0 under load); n = 128 still misses the clock

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task X65 (SAT witness, after X61).

## Profile and change (`experiments/claude_x65_hole_oracle.py`; X53 unchanged)

* **Profile.** On X61's first adder n = 128 instance, X53 makes 640 oracle calls at about 52 ms each, which is 33 of its 36 s. Every call is SAT. A query fixes every occupying literal of one hole, and on an adder that fixes all gate inputs.
* **X65 is X53's solve, copied, with one change: the oracle.**
  * Each hole keeps a clause index built once (`HoleUP`).
  * A query propagates its units through the index.
  * A conflict answers "infeasible". A total assignment that satisfies every component clause (checked) is the answer model. Only an undecided query falls back to X53's fresh CDCL call.
* **No learned clauses are kept.** V89 has no assumption interface; what is reused is the index.
* **Same instance:** 35.6 → 9.7 s, with all 640 queries decided by UP.
* **Inputs:** X61's 80 (adder / mto, n = 96, 128) and X24's 246 (adder / mto, n = 16, 32, 64).
* **Run:**
  * X53 (seed `pair`) and X65, each in one cold process, RLIMIT_CPU = 10 s;
  * models checked by `verify_model`;
  * load about 20, 3 jobs.
  * **Command:** `python3 -m experiments.claude_x65_hole_oracle WORKDIR`
  * **Base:** `705dfa0c`.
* **Results files:**
  * `run.jsonl` sha256 `cf3b9d75…fea`;
  * `run.json` sha256 `eb170892…35f0`.

## Result: 0 rejected models, 0 errors, 0 instances lost

| panel | family | n | X53 | X65 | CPU on shared models, X53 → X65 |
|---|---|---|---|---|---|
| X61 | adder | 96 | 0 | **16** (7.7–8.6 s) | — |
| X61 | adder | 128 | 0 | 0 | — |
| X61 | mto | 96 / 128 | 20 / 20 | 20 / 20 | 96.0 → 104.7 s; 175.7 → 185.8 s |
| X24 | adder | 16 / 32 / 64 | 39 / 38 / 39 | 39 / 38 / 39 | 29.6 → 28.1; 53.7 → 46.7; 177.8 → **133.4 s** |
| X24 | mto | 16 / 32 / 64 | 41 / 41 / 41 | 41 / 41 / 41 | 27.6 → 28.0; 39.3 → 40.5; 90.1 → 99.3 s |

* **Adder n = 96 under load.** X53 solved 16 / 20 of these at 6.4–6.8 s in X61 at load about 5. At load about 20 it misses the clock on all 20. X65 answers the same 16 at 7.7–8.6 s, with every query decided by UP (476–480 per instance; one CDCL fallback in total).
  * The other 4 are X61's three CDCL-UNSAT instances and its one undecided forced instance.
* **Adder n = 128 still fails.** X65 needs about 9.7 s for the solve alone at this load, plus about 1 s to parse.
* **On mto the index does not help.** Fixing the occupying literals does not decide the modulo-totalizer component by UP: of 78,050 queries over the run, 45,019 fell back to CDCL, 31,987 were answered SAT by UP and 1,044 UNSAT by UP. So X65 costs 5–10% more there (the index plus a failed UP before each CDCL). On adder n = 64 it saves 25%.

## Consequence

* **For gate-network holes (adders), pair-first's oracle is unit propagation.** One cheap index per hole replaces the CDCL calls, which recovers adder n = 96 within one clock under load.
* **Not adopted as-is.** n = 128 needs about 2× more speed, which means a compiled UP or fewer queries (X53's augmenting chains re-query the same hole often). The mto overhead argues for using the UP oracle only where it decides, e.g. switching a hole back to CDCL after its first undecided query. That is not implemented here.

## Files

* Code: `experiments/claude_x65_hole_oracle.py`
* Results: `experiments/results/x65-hole-oracle/run.jsonl`, `run.json`
