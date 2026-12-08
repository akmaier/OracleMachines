# F74: certificates covering collapsed groups

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F73.

* **Base revision:** `6b2c7c90`.
* **Replay command (~20 min):** `python3 -m experiments.claude_f74_collapse_certificates`
* **Code:** [`experiments/claude_f74_collapse_certificates.py`](../../experiments/claude_f74_collapse_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f74-collapse-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f74-collapse-certificates/certificates.json).
* **Load.** F75's freeze was running at the same time; the check timings
  are indicative.

## Certificate and checker

**The certificate** is F67's plus `collapsed`: the groups whose strong-lane
signatures (`F73.probe_signatures`) are equal across their covers.

* A cover with a nonzero choice in a collapsed group is **skipped**. It
  carries neither a pruned table nor a kernel.
* Each skipped cover is justified by its sibling, the same cover with the
  collapsed groups set to cover 0. The sibling's strong kernel equals the
  skipped cover's (F73), and the sibling must itself be pruned or refuted.

**The checker** is F67's with two changes:

* the probes' signatures are recomputed, and every collapsed group must
  have equal signatures across its covers;
* completeness: every cover is pruned, refuted, or skipped with a sibling
  that is pruned or refuted.

## Results

| set | inputs | accepted | kernels checked (F67 → F74) | check CPU, F67 → F74 (total / max) |
|---|---:|---:|---|---|
| g = 7 | 11 | **11** | 622 → 355 | 70.0 / 11.5 s → 46.9 / 9.7 s |
| g = 8 | 12 | **12** | 1,152 → 513 | 164.4 / 25.1 s → 79.0 / 13.4 s |
| g = 9 | 10 | **10** | 1,896 → 856 | 305.1 / 81.3 s → 141.8 / 41.6 s |

* **Forgery: a group with differing signatures marked collapsed**, with
  its skipped covers removed from the certificate. It was rejected in all
  three sets ("collapsed group has differing signatures").
* **g9_39:** 256 kernels instead of 512; the check takes 41.6 s instead of
  81.3 s.
* **Against F17's full check** the cost is now about 3.4× lower at g = 7
  (158.5 s → 46.9 s) and 4.9× lower at g = 8 (387.5 s → 79.0 s).

## Soundness

What this rests on, beyond F67:

* **The signature argument (F73).** The strong lane reads, per port, only
  its diagonal and whether it is excluded. Equal per-group signatures,
  taken as a multiset over tables with cover-independent remaining
  content, therefore give equal strong layers and so equal kernels.
* **Evidence.** F73's sibling check found 0 mismatches over all 33 inputs.
* **What the checker re-verifies itself:** the signatures, from probes it
  recomputes from the original clauses.
