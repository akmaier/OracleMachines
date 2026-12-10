# W65: component order inside cap4s

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W65.

* **Code:** [`experiments/claude_w65_component_order.py`](../../experiments/claude_w65_component_order.py)
* **Command:** `python3 -m experiments.claude_w65_component_order`
* **Output:** [`run.json`](../../experiments/results/w65-component-order/run.json)
* **Inputs:** W59's 240 frozen inputs (hashes checked against W59's
  manifest) and W60's 40.

## Variants of W54's step

Both run inside W8b's route with a 4 s blind step, at 10 CPU s.

* **nodiv:**
  * Cap of 4 components.
  * Components whose top candidate modulus q does **not** divide their
    element count come first, then by size.
  * A satisfiable exact cover by q-blocks needs q | n.
  * The element count is the number of the component's groups that are
    all-positive source clauses, i.e. at-least-one clauses. V101's plain
    groups miss Sinz-encoded elements: the real Count_5 component had 0
    plain groups.
* **share:**
  * No cap.
  * Components smallest first.
  * Each attempt gets an equal share of the remaining slice.

**Comparators:** the cap4s and uncapped `component` arms recorded by
W59 / W60.

## Results

| set | n | component (uncapped) | cap4s | **nodiv** | share |
|---|---|---|---|---|---|
| W59 UNSAT plain | 60 | 50 | 50 | 47 | 47 |
| W59 UNSAT with decoys | 60 | 28 | 28 | **29** | 24 |
| W59 SAT, plain and with decoys | 120 | 0 | 0 | 0 | 0 |
| **W60 (refuting component at rank 4–8)** | 40 | 40 (modq 40) | 24 (modq 8) | **37 (modq 33)** | 34 (modq 34) |

0 wrong. CPU per set is within ±6 % across arms; see `run.json`.

* **nodiv repairs most of W60's failure:** 37 of 40 against cap4s's 24.
  Its modular step decides 33 of 40, against 8 for cap4s.
* **On the held-out W59 decoys it is level:** 29 against 28.
* **share is worse on every set.** Splitting the slice starves the real
  component on W59.

### Two caveats, both found in the rows

1. **The 3 W60 misses are all renamed copies**: `q5_s5_l0`, `q5_s7_l0` and
   `q5_s7_l2`.
   * V88's signed renaming flips literal signs, so at-least-one clauses
     stop being all-positive and the element count becomes 0.
   * **nodiv's test is not sign-invariant.** Counting groups that are
     source clauses, whatever their signs, would fix that. Not run.
2. **The 3 plain W59 losses are budget-edge effects, not ordering.**
   * They are `q5_sinz` and `q5_ladder` with n = 202. The recorded cap4s
     arm took 3.6–3.8 s, and here they reach the 4 s slice (4.08–4.10 s).
   * With one component, nodiv's order equals cap4s's. The difference is
     the counting overhead plus machine load: this run shared the machine
     with about 10 other jobs, and the recorded arms ran under less load.
   * The same effect appears in W58's paired rerun, and W74 measures it.
   * Comparisons against recorded arms at the slice edge are therefore
     not reliable.

## Recommendation

* Use **cap4s with nodiv order and a sign-invariant element count** in the
  next freeze (W67). Check it there against cap4s **in the same process**.
* Do not use `share`.
