# W84: pigeon-first orientation

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W84.

* **Code:** [`experiments/claude_w84_pigeon_orientation.py`](../../experiments/claude_w84_pigeon_orientation.py)
* **Command:** `python3 -m experiments.claude_w84_pigeon_orientation`
* **Output:** [`run.json`](../../experiments/results/w84-pigeon-orientation/run.json)

## Method

1. **Candidate pigeons.** Take the clauses of **maximum length**, if at
   least 3, and greedily keep a family F of variable-disjoint clauses.
2. **Pigeon signs.** Flip the variables that occur negatively in F, so
   that every clause of F becomes all-positive.
3. **Other signs.** Choose the other variables' signs so that **no clause
   outside F becomes all-positive.** V74 would read such a clause as a
   pigeon. This is a small SAT problem with one "keep" variable per
   auxiliary, solved by V89's CDCL.
4. **Capacity.** Run W34's capacity step on the flipped copy.
5. **Fallback.** If F has fewer than 3 clauses, or no valid signs exist,
   use W34's `oriented_capacity` (W52's rule). The fallback was never
   used here.

### Development notes

These are recorded because they explain the design.

* **Using all clauses of length ≥ 3 as candidates** also picked up the
  encodings' own clauses. At n = 16 the family had 57 clauses instead of
  17 pigeons, and the hole structure broke.
* **Majority-negative signs for the auxiliaries** left 29 all-positive
  non-pigeon clauses even on originals. **Local search** stalled with
  13–21 such clauses at n = 64.
* **The SAT formulation always found signs** with 0 extra all-positive
  clauses.

## Results

Both arms run interleaved in one process, at 10 CPU s each. `w52` is W34's
frozen oriented step. 0 wrong.

| panel | n | w52 | **pigeon** | gained | lost | CPU w52 / pigeon |
|---|---|---|---|---|---|---|
| mixed PHP (W76), originals | 5 | 0 | **5** | 5 | 0 | 3.7 / 3.4 s |
| mixed PHP, shuffles | 5 | 0 | **5** | 5 | 0 | 6.0 / 5.1 s |
| **mixed PHP, signed renamings** | 20 | 0 | **16** | 16 | 0 | 228 / 52 s |
| W10, originals | 72 | 0 | 30 | 30 | 0 | 4.1 / 348 s |
| **W10, renamings** | 144 | **55** | 23 | 2 | **34** | 659 / 1,236 s |

### Mixed-encoding PHP: the repair works

* All renamings up to n = 64 are decided in 0.02–2.4 s, with exactly the
  n + 1 pigeons and the n holes found.
* The 4 misses are the n = 128 renamings. All 128 holes are found, but
  the capacity step runs past 10 s.
* W52 decides none of the 30.

### W10's orientation panel: a regression on its own

**Renamings: 23 decided against W52's 55** (2 gained, 34 lost).

* The losses are spread over totalizer (11), bubble (11), commander (10)
  and Sinz (2).
* W10's encodings put long clauses in the hole encodings too, so "the
  longest disjoint clauses" is not the pigeon set there. This is
  unverified.
* Pigeon-first is also slower overall: 1,236 against 659 s.

**Originals** are canonical, so W52 skips them (0). In W34's route the
plain capacity step before the orientation step decides them anyway. The
30 gains are therefore not gains for the route, and the 348 s spent on
them would be wasted.

**Running both** — W52 first, then pigeon-first only when W52 declines —
reaches 57 on W10's renamings (55 + 2), adds 16 on the mixed renamings,
and loses nothing.

## Recommendation

* For W67, add pigeon-first as a **second** oriented step after W52's,
  with its own slice, instead of replacing W52.
* The CPU cost on inputs where W52 already declined needs measuring
  within W67's freeze.
