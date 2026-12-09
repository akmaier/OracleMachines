# V69: a held-out timetabling family for the capacity certificates

Written by Opus (Claude Opus 5.5) on 2026-12-09 for todo.md task V69.

* **Freeze:** [`manifest.json`](../../experiments/results/claude-v69-timetabling/manifest.json)
  holds 72 instances (seed 20261269). It was committed in `2b24482b`,
  before the run.
* **Replay (about 40 min):** `python3 -m experiments.claude_v69_timetabling`.
* **Code:** [`experiments/claude_v69_timetabling.py`](../../experiments/claude_v69_timetabling.py).
* **Output:** [`run.json`](../../experiments/results/claude-v69-timetabling/run.json).

## Family

Each instance schedules courses into slots:

* every course takes at least one of its 2–3 allowed slots;
* every slot has k rooms, with at-most-k encoded per slot by subsets, a
  Sinz counter or a totalizer, chosen at random;
* random pairs of conflicting courses may not share a slot;
* noise adds 0, 1 or 2 random 3-clauses per course, over the slot variables.

Ground truth is by construction:

* **UNSAT:** a planted set of k·q + 1 courses can only use q slots.
* **SAT:** a planted assignment that respects capacities and conflicts,
  with every noise clause satisfied by it.

A sampled pair was confirmed by Z3. The panel crosses a = 60, 120, 240
courses, k = 2, 3, noise 0–2 and 2 seeds: 36 UNSAT and 36 SAT instances.

**Process note.** The first version had a/4 slots, which is too few to seat
all courses. It was fixed before the freeze.

## Results (10 CPU s each; 0 wrong; **0 certificates on 36 SAT controls**)

| UNSAT | V66 (capacity, reuse) | V63 (Hall, capacity 1) | V48 dispatch |
|---|---|---|---|
| noise 0 (12) | **12** | 0 | 8 (CDCL) |
| noise 1 (12) | **0** | 0 | 10 |
| noise 2 (12) | **0** | 0 | 8 |
| **total (36)** | 12 | 0 | 26 |

* V66 or V48 decides 30 of 36. The six decided by neither are k = 3,
  with a = 120 and noise 2, or a = 240 and noise 1–2.
* **Without noise, the capacity certificate generalizes:** V66 decides 12
  of 12 with mixed encodings and conflicts, in at most 3.8 s, while CDCL
  loses a = 240.
* **With noise, V66 decides 0 of 24.** This is the premise V66 inherited
  from V62: a hole is the connected component of the non-pigeon clauses.
  A noise 3-clause with a negative literal joins slot variables from
  different slots, which merges their components. The hole's V becomes the
  union of several slots. A capacity is still proved for it, but it is too
  large to make the planted set deficient.
* V63 decides 0, as expected: capacity-1 Hall cannot express k ≥ 2 rooms.
* All 36 SAT controls are decided by V48's CDCL.

## Follow-up (V70)

The hole builder needs to resist noise, as the Hall search needed in
V53–V59:

* join variables only through clauses that contain a non-pigeon (auxiliary)
  variable, or through all-negative clauses;
* treat pigeon-variable-only clauses with a positive literal as noise;
* if an all-negative clause would merge two components that each already
  hold their own encoding (auxiliaries, or a complete subset family), drop
  it as noise.

The certificate stays sound in every case. `local` may be any subset of
source clauses, and dropping clauses can only make a capacity proof harder
to find.
