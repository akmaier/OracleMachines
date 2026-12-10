# W77: sign-invariant element counts for nodiv

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W77.

* **Code:** [`experiments/claude_w77_signed_nodiv.py`](../../experiments/claude_w77_signed_nodiv.py)
  (`--b` runs W77b).
* **Output:**
  * [`w77-signed-nodiv/run.json`](../../experiments/results/w77-signed-nodiv/run.json)
  * [`w77b-src3-nodiv/run.json`](../../experiments/results/w77b-src3-nodiv/run.json)
* **Inputs:** W59's 240 (hashes checked) and W60's 40.
* **Arms:** interleaved per input in one process. W8b's route, 4 s blind
  step, 10 CPU s.

## The counts compared

nodiv (W65) puts first the components whose top candidate modulus q does
not divide their element count. The element count is a proxy, and three
were tried.

| arm | element count = the component's groups that are … |
|---|---|
| `nodiv` (W65) | all-positive source clauses (at-least-one clauses) |
| `nodiv_signed` | source clauses of length ≥ 2, any signs |
| `nodiv_src3` (W77b) | source clauses of length ≥ 3, any signs |

The motivation: under a signed renaming the all-positive count drops to
about 0, which caused W65's 3 W60 misses.

## Results

0 wrong in both runs.

| set | cap4s | nodiv | nodiv_signed | nodiv_src3 |
|---|---|---|---|---|
| W60 originals (20) | 12 | **20** (20 in W77b) | 18 | 16 |
| W60 renamed (20) | 12 | 17 (16 in W77b) | **18** | 16 |
| W59 UNSAT with decoys, original (30) | 14 | **16** (14 in W77b) | 14 | 13 |
| W59 UNSAT with decoys, renamed (30) | 14 | 13 (12 in W77b) | **14** | 13 |
| W59 UNSAT plain (60) | 46 | 46 | 46 | 46 |
| W59 SAT (120) | 0 | 0 | 0 | 0 |

`nodiv` appears in both runs. Its two values on W59's decoys (16 and 14
on originals) show the run-to-run noise at the 4 s slice: about ±2
inputs.

* **No proxy dominates.**
  * `nodiv` is best on originals: 20 of 20 on W60.
  * The sign-invariant counts are equal on originals and renamings, as
    intended, but lose on originals.
* **Every proxy miscounts some component.** On W60 `q5_s5_l0`, the true
  element counts are 51 for the real Count_5 and multiples of 3 for the
  decoys.
  * The all-positive count gives 51 for the real component and 18 for the
    smallest decoy: both correct. It gives 34 for one decoy, whose true
    count is 33.
  * The length ≥ 2 count includes the closure pass's binary groups: 153
    for the real component, 66 for that decoy.
  * The length ≥ 3 count gives 51 and 33, both correct, but 17 for the
    smallest decoy. That is misread as a real-like component.
* **Against cap4s, every variant helps on W60:** 16–20 against 12 on each
  half. On W59 the gains are within noise.

## Reading and recommendation

* The q ∤ n test needs the **exact** element count: the number of
  exactly-one constraints in the component. Clause-count proxies get it
  wrong by one or more on some components, and one error flips the order.
* A sound count would identify each element's exactly-one group, i.e. its
  at-least-one clause plus all pairwise exclusions. That is RUP-checked in
  W8b's step anyway, so its cost is known. **Not done.**
* **For W67:** use cap4s with W65's `nodiv` (all-positive count). It is
  best on originals and no worse than cap4s anywhere. Its weakness on
  signed renamings, about −3 on W60, is recorded.
