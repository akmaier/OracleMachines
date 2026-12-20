# D20-09 — of S19-02's 33 completed rows only 12 have stage events: v67 ×9 and cdcl ×3. For those, worker CPU = (CPU before the deciding route started) + solve + emission + in-process verification, with nothing else unallocated. The pre-route share is 0.92–5.94 s and is the largest single component in half of them. The other 21 rows (gate routes: family_shape, construct, pair_first_pair, matching_model, cdcl_first) have no stage events, so only their worker total is known

Task (todo.md D20-09): audit stage accounting in S19-02. For every completed row, reconcile the worker total to the recorded stage intervals and any unallocated CPU. Mark missing stage events explicitly, and do not invent a solve time.

## How the columns were made (`experiments/claude_d17_02_budget.py`, `stages()`; S19-02 reused it)

From the worker's event stream (not stored; D20-08), three event times were kept for the deciding route X: `route_X` (start), `emit_X` and `verify_X`. With `final` = the worker's last CPU:

| Column | Definition |
|---|---|
| solve_cpu | emit − route_start |
| emission_cpu | verify − emit |
| inprocess_verify_cpu | final − verify |
| worker_cpu | final |

The only part not stored is **route_start itself**. It equals worker_cpu − solve − emission − verify, which is the CPU spent before the deciding route began: imports, the union preamble, gate declines and earlier plan steps.

If `emit_X` or `verify_X` is absent, all three columns are null and the note "route without stage events (gate route)" is set.

## Reconciliation (33 completed rows; values in s, from `experiments/results/s19-02-quiet/runs.jsonl`)

**With stage events (12 rows): pre-route + solve + emission + verify = worker CPU exactly** (by construction, to rounding).

| id | Arm(s) | Route | Worker | Pre-route (unallocated) | Solve | Emission | In-process verify | Checker | Total | Fits 10 s |
|---|---|---|---|---|---|---|---|---|---|---|
| 02298 | v7k25 | v67 | 9.852 | 3.782 | 2.393 | 2.399 | 1.278 | 1.296 | 11.148 | no |
| 02774 | v7k23 / t / 25 | v67 | 6.069–6.093 | 0.940–0.950 | 2.318–2.324 | 2.075–2.096 | 0.725–0.738 | 0.624–0.629 | 6.69–6.72 | yes |
| 02776 | v7k23 / t / 25 | v67 | 5.891–6.136 | 0.921–0.974 | 2.275–2.363 | 2.017–2.123 | 0.672–0.710 | 0.574–0.603 | 6.47–6.74 | yes |
| 02910 | v7k23 / t / 25 | v67 | 8.932–8.952 | **5.942–5.944** | 1.473–1.479 | 1.200–1.220 | 0.311–0.317 | 0.311–0.321 | 9.25–9.26 | yes |
| 03446 | v7k23 / t / 25 | cdcl | 9.192–9.237 | **5.513–5.537** | 3.673–3.696 | 0.000–0.001 | 0.003–0.005 | 0.063–0.065 | 9.26–9.30 | yes |

**Without stage events (21 rows): only the worker total is recorded.** solve, emission and verify are **missing**, and no solve time is inferred.

| Route | Rows (id arm: worker CPU) |
|---|---|
| family_shape | 02582 v7k23 6.972, v7k23t 5.947, v7k25 9.040; 02870 v7k23 8.308, v7k23t 8.537 |
| construct | 02798 v7k23 8.634, v7k23t 9.341; 02830 v7k23 7.120, v7k23t 7.849, v7k25 8.249 |
| pair_first_pair | 02871 v7k23 9.272; 02895 v7k23 8.012, v7k23t 8.138 |
| cdcl_first | 02583 v7k23 2.632, v7k23t 2.633 |
| matching_model | 02583 v7k25 2.486; 02807 v7k25 2.988; 02871 v7k25 3.277; 02895 v7k25 3.024; 02903 v7k25 3.561 |

**Reading.**

- **Pre-route CPU is most of the cost where the route comes late in the plan.** For 02910 (v67) and 03446 (cdcl), 5.5–5.9 s, about 60 % of the worker total, is spent before the deciding route starts. This matches the 1.5 s w8 slice plus the v67 slice before cdcl. The deciding route then needs only 3.0 s (v67) or 3.7 s (cdcl).
- **02298** misses the 10 s budget because of its 3.8 s pre-route share plus 2.4 s of emission and a 1.3 s checker.
- **For gate routes the breakdown cannot be recovered.** Their stages were never emitted by the routes, and the event stream was not stored (D20-08). The "gate route" note applies to all 21, including cdcl_first and matching_model.

**Answer.** All 12 rows with stage events reconcile exactly: unallocated = pre-route CPU, 0.92–5.94 s. All 21 gate-route rows are marked as missing stage events; their solve / emission / verify split is unknown, and no value is substituted.

Data: `experiments/results/s19-02-quiet/runs.jsonl`.
