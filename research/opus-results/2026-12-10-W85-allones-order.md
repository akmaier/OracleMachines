# W85: component order by all-ones consistency

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task W85.

* **Code:** [`experiments/claude_w85_allones_order.py`](../../experiments/claude_w85_allones_order.py)
* **Command:** `python3 -m experiments.claude_w85_allones_order`
* **Output:** [`run.json`](../../experiments/results/w85-allones-order/run.json)

## Revised premise

The row asked for an exact element count. **No count independent of the
generator exists.** The closure pre-pass adds genuine exactly-one groups
over auxiliary variables, and the modular argument uses them as well.

What can be tested exactly is the cheapest certificate: the sum of all of
a component's group equations, Σ_v deg(v)·x_v = |G| (mod q).

* **Consistent case.** When every degree and |G| are divisible by q, that
  combination is consistent. This is the signature of a satisfiable exact
  cover, such as a decoy, so such components go **last**.
* **Order:** first by all-ones consistency, then by size; cap 4, as in
  cap4s.
* **No proxy needed.** The test is sign-invariant and uses no element count.
* **The all-ones combination never refuted a real component** on the
  inputs inspected. The closure groups make their degrees non-uniform.

## Results

Both arms run interleaved in one process: W8b's route, 4 s blind step
slice, 10 CPU s. Inputs are W59's 240 (hashes checked) and W60's 40.
0 wrong.

| set | nodiv (W65) | **allones** |
|---|---|---|
| W60 originals (20) | **20** | 17 |
| W60 renamed (20) | 17 | 17 |
| W59 UNSAT with decoys, original (30) | **16** | 14 |
| W59 UNSAT with decoys, renamed (30) | 13 | 14 |
| W59 UNSAT plain (60) | 48 | 47 |
| W59 SAT (120) | 0 | 0 |

* **Sign-invariant as intended:** 17 and 17 on W60.
* **It loses on originals,** the same pattern as the sign-invariant
  clause counts in W77: 17 against 20 on W60, 14 against 16 on W59's
  decoys.
* **The likely reason** is that some decoys have non-uniform degrees after
  the closure pass, so they are not recognised as consistent and stay in
  front. In W60 `q7_s7_l2`, the decoys of size 22 and 46 have 2 of 42 and
  2 of 90 variables with degrees not divisible by 3. This was read off the
  inspection run, not measured per row.
* **CPU is higher** on W60: 35 against 22 s.

## Conclusion

* All four orders tried so far trade originals against renamings:
  * nodiv (W65);
  * signed counts at length ≥ 2 and ≥ 3 (W77);
  * all-ones consistency (this task).
* **None dominates.** nodiv remains the choice for W67.
* A sign-invariant order that keeps nodiv's results on originals would
  need to recognise a decoy's exactly-one structure without the closure
  groups. One way is to compute degrees over the plain V101 groups only.
  Not tried.
