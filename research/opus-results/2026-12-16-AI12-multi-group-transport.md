# AI12 (confirmed, weak control): Replacing every edge-predicate group in a multi-group source by its cover summary leaves every checked verdict unchanged. That holds on 20 sources with 2–4 variable-disjoint groups each, a random context tying them together, and held-out signed permutations: 20 / 20 agree (18 SAT, 2 UNSAT). The equal-cost missing-edge control also agreed on all 20, because no random context hit its distinguishing pin. Random contexts rarely expose a wrong summary (AG10: 2 of 288), so this panel confirms safety but is weak evidence that the check is needed

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AI12.

## Why the claim follows

Apply AG10's theorem one group at a time. When group i is replaced, every other group, summarised or not, belongs to the context of group i, because the groups are variable-disjoint and the context touches only their interfaces. Group i's summary has the same projection relation (AC9), so the verdict is unchanged. Induction over the groups gives the whole replacement.

## Experiment (`experiments/claude_ai12_multi_group_transport.py`)

**Sources (20, seed `ai12:src`).**
* Each has g = 2–4 groups.
* Group i is AC9's direct edge-predicate circuit A(G_i) on its own interface, with n = 6–8 and edge probability 0.4.
* The groups are variable-disjoint.
* The context has 4–80 random 3-clauses over all interfaces plus 8 fresh variables, and some random output units.

**Versions.**

| version | groups |
|---|---|
| original | every group direct |
| summary | every group replaced by its cover circuit B(G_i, C_i) |
| control | group 0 replaced by an equal-size missing-edge summary (AG10's swap), the rest by covers |

**Transport and checking.** Each version is renamed by a held-out signed permutation with literal and clause shuffle (seed `ai12:transport:…`). It is decided by V89 and checked on its own bytes: models by evaluation, refutations by `check_rup`.

**Results files:** `run.jsonl` `ee4d1d50…`, `run.json` `292ea4d8…`.

| | count |
|---|---|
| sources | 20 (groups per source 2–4) |
| original verdicts | SAT 18, UNSAT 2 |
| checked verdicts | 20 / 20 per version |
| **summary agrees with original** | **20 / 20** |
| control agrees with original | 20 / 20 (no random context exposed it) |

## Reading

* **The composition argument carries over to whole sources with several summarised groups,** and the held-out transport changes nothing.
* **The control did not separate here.** A wrong summary is only exposed by contexts that pin the uncovered edge's endpoints with the output off. Random 3-clause contexts almost never do, as in AG10's 2 of 288. A stronger panel would add, per source, the distinguishing-pin context for one group (AG10 did; 24 / 24 separations), and would need more UNSAT originals than the 2 here.
* **In practice,** a reuse step must run AC9's per-pin projection check on the interface before substituting, not rely on random testing.

## Files

* Code: `experiments/claude_ai12_multi_group_transport.py`
* Results: `experiments/results/ai12-multi-group-transport/run.jsonl`, `run.json`
