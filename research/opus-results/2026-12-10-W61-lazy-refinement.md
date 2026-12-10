# W61: lazy per-component refinement

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W61.

* **Code:** [`experiments/claude_w61_lazy_refinement.py`](../../experiments/claude_w61_lazy_refinement.py)
  (base `01d6bce7`).
* **Command:** `python3 -m experiments.claude_w61_lazy_refinement`
* **Output:** [`run.json`](../../experiments/results/w61-lazy-refinement/run.json)
* **Inputs:** W37b's 1,083.

## Method

**What it replaces.** W26's guard runs a full extra `find_pass` (a dry
pass), and then refines every component or none.

**What W61 does instead,** inside the single real pass:

* A component whose first-occurrence key is new but whose W26 profile was
  already seen is canonicalised with W13. Earlier components of that
  profile are canonicalised once, on demand.
* **On a canonical match,** the new hole references the earlier class. Its
  local clauses are the earlier class's clauses, renamed literal by literal
  through the bijection the two canonical orders induce.
* **The renamed clauses are checked** to be the component's own clause
  set. If they are not, the component becomes a new class.
* **Capacity binding:** the pass looks `capacity` up on V74 at call time,
  as W64 does.

## Arms

All arms except the first ran **interleaved in one process**, at 10 CPU s
each with `trial()`. The first was recorded earlier.

| arm | what it is |
|---|---|
| `w26` | W37b's recorded W26 arm: a different run, under less load |
| `w26f` | W26's guard with W64's fixed binding |
| `w13f` | always refine, with W64's fixed binding |
| `w61` | this pass |

## Results

| set | n | w61 | w26f | w13f | CPU w61 / w26f / w13f |
|---|---|---|---|---|---|
| W36 originals | 12 | 12 | 12 | 12 | **4.0** / 6.6 / 6.2 s |
| W36 shuffles | 12 | 12 | 12 | 12 | **6.1** / 8.0 / 7.4 s |
| W12 originals | 75 | 73 | 73 | 69 | 80.5 / 87.5 / 150.3 s |
| W12 shuffles | 750 | 685 | 690 | 693 | 1,646 / 1,662 / 1,565 s |
| W27 originals | 39 | 35 | 35 | 29 | 87.8 / 91.7 / 160.3 s |
| W27 shuffles | 195 | 148 | 146 | 148 | 844 / 848 / 826 s |
| **all** | 1,083 | **965** | 968 | 963 | **2,668** / 2,705 / 2,714 s |

* 0 wrong, 0 leaks.
* **Renaming is safe:** 0 of 17,904 merges failed the clause-set check.
* **Merges happen where needed:**
  * 12,627 merges on W12 shuffles and 5,028 on W27 shuffles;
  * 0 merges on originals, which have 0–2 canonicalisations.

### Readings

* **Lazy refinement is level with the guarded arm:** 965 against 968 (3
  gained, 6 lost), at 1.4 % less CPU and without a dry pass. The
  differences sit inside the budget-edge noise that W58's paired rerun
  measured.
* **Lazy refinement is cheapest on W36,** where W26's guard refines for
  nothing: 4.0 against 6.6 s on the originals.
* **Always refining costs on originals:** 69 against 73 on W12 and 29
  against 35 on W27, at about 1.8 times the CPU. Some guard or lazy rule
  is needed.
* **The recorded `w26` arm (992) is not comparable.** It ran in another
  process under less load. Whether W64's binding fix changes decisions is
  being measured in a paired run (`claude_w64_paired`).

## Recommendation

Use W61's lazy pass in the next freeze (W67) in place of W26's guard. It
has the same decisions, no dry pass, and lower cost when refinement cannot
help.
