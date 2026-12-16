# AI2 (claim fails): An exact-cover-aware local search finds none of AH6's four large SAT remainder sources within 10 s (0 of 20 seeded runs, 135,000–287,000 steps each). The sources are exact4_sat_164, its renamed twin, random_sat_198 and its renamed twin. The search reads the bytes' structure (long "element" clauses plus binary conflicts, oriented through any signed renaming) and makes WalkSAT moves restricted to repairing flips. These are exact-cover instances (492 / 594 sets, 11,818 / 8,020 clauses) and remain offline-only

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI2.

## Method (`experiments/claude_ai2_exact_cover_search.py`)

**Structure.**
* Long clauses (width ≥ 3) are elements.
* Every variable is oriented so that its literal in the long clauses is positive. Signed renamings are undone this way, and no source had a variable with both signs in long clauses.
* Under that orientation, each source is "every element covered by at least one chosen set" plus binary conflicts that forbid two sets sharing an element, i.e. an exact cover.

| source | sets | clauses |
|---|---|---|
| exact4 (164) | 492 | 11,818 (11,654 binary conflicts) |
| random_sat (198) | 594 | 8,020 (7,822 binary conflicts) |

**Search.** WalkSAT-style:
* pick a violated constraint (uncovered element, violated conflict or side clause);
* apply its least-breaking repairing flip, or with probability 0.3 a random one.

**Runs.** 9.5 s per run under a 10 s CPU clock, 5 seeds per source. A model would be mapped back through the orientation and checked by verify_model on the original bytes. Load ≈ 6.

**Results files:** `run.jsonl` `fbe465ac…`, `run.json` `3cb2e3ff…`.

## Result

| W6 id | source | seeds solved | steps per run | z3 (AG1) |
|---|---|---|---|---|
| 03080 | exact4_sat_164 | 0 / 5 | about 135,000–141,000 | unknown at 120 s |
| 03118 | exact4_sat_renamed_164 | 0 / 5 | 139,000–145,000 | unknown at 120 s |
| 03172 | random_sat_198 | 0 / 5 | 262,000–271,000 | unknown at 120 s |
| 03190 | random_sat_renamed_198 | 0 / 5 | 270,000–287,000 | unknown at 120 s |

## Reading

* **Exact cover is a hard core for local search.** Each repairing flip of a conflict uncovers elements, and each cover creates conflicts. AH2's plain probSAT stalled the same way, and z3 found no model in 120 s on any of the four.
* **The orientation step works:** the renamed twins have the same structure after un-signing. So the obstacle is search, not recognition.
* **What would help, untested:** an exact-cover-specific complete method, such as Knuth's dancing-links (Algorithm X) with a 10 s cap, or reading the generator's planted cover if one exists. Both need their own row.

## Files

* Code: `experiments/claude_ai2_exact_cover_search.py`
* Results: `experiments/results/ai2-exact-cover-search/run.jsonl`, `run.json`
