# W104: the cold timeouts left after W103

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W104.

* **Code:** [`experiments/claude_w104_cold_timeouts.py`](../../experiments/claude_w104_cold_timeouts.py)
* **Command:** `python3 -m experiments.claude_w104_cold_timeouts W6WORKDIR W24WORKDIR`
* **Output:** [`run.json`](../../experiments/results/w104-cold-timeouts/run.json)

## Inputs and measurements

The inputs are the 33 W31-open UNSAT sources that still time out in
W103's capacity-first cold route: 16 from W6 and 17 from W24.

Each source is measured in-process:

* **dry:** V74's hole finding alone;
* **find:** V74.find with V81's fast capacity, in a 60 s slice;
* **verify:** if a certificate is found, proof sharing (W103) and then
  the standalone verifier on the source's bytes.

## Results

| phase that crosses the cold 10 s | n | which |
|---|---|---|
| **search:** no certificate from the plain CNF within 60 s | **20** | 10 W10 signed renamings, all 6 W23 adder instances, v61 `sched_4_200`, v62 `wphp_subset_5_4`, v95, v104 |
| **find:** found, but the search alone exceeds 9 s | 7 | v72 commander / adder at k ≥ 3, n = 64; v61 `wphp_4_5`, `sched_4_400`; v62 `sched_subset_4_400` |
| **verify:** found, but find plus verification exceeds 9.5 s | 2 | v61 `wphp_3_8`; W10 `commander_4_48` original |
| **margin:** fits into 10 s in-process | 4 | v62 `wphp_sinz_5_64`, v72 bubble / order / adder_2 at n = 64 |

* **All 13 certificates found within 60 s verify.**
* **The "search" group has no hole structure in the plain CNF.**
  * The W10 renamings show 1 component (one shows 414), against 24–48
    holes in their originals. The pigeons are mixed-sign, so V74 sees no
    pigeons.
  * W103 tries the plain CNF first and orients only afterwards, in the
    same 10 s. The plain attempt uses the budget.
  * **W100's orientation-first route is the right one for these.** It
    certified 27 of W10's open renamings, and all of these were among its
    misses or its timeouts.
* **W23's local-exclusion adder instances** (`adder_*_201`, `adder_*_101`)
  have no capacity structure in either presentation. That fits W23's
  design: the exclusions are local, so no hole is detected.
* **"Margin" (4):** these fit into 10 s in-process (5.5–7.6 s find plus
  1.6–2.8 s verification) but timed out in the cold run.
  * The cold run's extra cost (import, writing a multi-megabyte
    certificate, the in-run V68 check) and machine load explain it.
  * W74's noise floor would quantify it.
* **The 60 s slice was not always enforced.** Six searches ran 73–115 s.
  The search code does not see the slice's signal between pure-Python
  loops. Results are unaffected; the times are as measured.

## What would close more of them

| group | remedy | expected |
|---|---|---|
| search on renamed W10 | **orientation first** (W100's order) with the full budget | most |
| find / verify on large k, n | a larger budget (20–60 s), or the explicit certificates (W42 / W63 / W70 / W87–W93) | all 9 found within 60 s |
| margin | rerun on a quiet machine | likely all 4 |
| W23 adder, v95 / v104 renamed | none on the capacity path | — |

**Explicit certificates cover the "find" group** where the families are
known: commander, adder and totalizer. Using them is generator-assisted,
as in W99.
