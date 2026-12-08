# F67: checkable certificates for pruned splits

Written by Opus (Claude Opus 5.5), 2026-12-08. This follow-up was added after F66.

* **Base revision:** `d71e5b6c`.
* **Replay command (~16 min):** `python3 -m experiments.claude_f67_pruned_certificates`
* **Code:** [`experiments/claude_f67_pruned_certificates.py`](../../experiments/claude_f67_pruned_certificates.py).
* **Output:** [`run.json`](../../experiments/results/claude-f67-pruned-certificates/run.json),
  [`certificates.json`](../../experiments/results/claude-f67-pruned-certificates/certificates.json)
  (33 certificates).

## Certificate

It extends F17's certificate (groups with clash literals, plus the list of
all joint minimal covers) with three fields:

* **probes:** for each cover index k, the choice (min(k, n − 1) per group)
  and the ports that discover + replay exclude under it;
* **pruned:** for each pruned joint cover, the emptied table (its enabled
  ports);
* **kernels:** strong-kernel hashes for the non-pruned covers only.

## Checker

It works from the original clauses and, like F17, shares only the router's
capture and repair replay.

1. **F17's group, clash-literal and cover-list checks.** These are taken
   verbatim from F17's `check` source, up to the kernel loop.
2. **Probes.** Each probe is recomputed (discover + replay must pass), and
   its excluded set must equal the certificate's. On each probe, the
   discovery components must partition the ports, and every forced port
   must lie in exactly one component (F52's precondition).
3. **Pruned covers.** The named table must be an active table of the
   source with all its ports in groups. Every port s must be in the
   excluded set of the probe whose choice for s's group equals the cover's
   choice for that group.
4. **Every other cover.** The kernel is rebuilt, its hash matched, and it
   is refuted by the independent DPLL.
5. **Completeness.** Every cover is either pruned or has a refuted kernel.

**What step 3 relies on.** Exclusions are local: a group's excluded ports
depend only on its own forced ports. That is a property of the router
code. F52 checked the precondition on 2,199 covers, and F66 confirmed
2,706 / 2,706 pruned covers by rebuilding their kernels.

## Results

| set | inputs | accepted | pruned covers | kernels checked | check CPU (total / max) | F17's full check |
|---|---:|---:|---:|---:|---|---|
| g = 7 | 11 | **11** | 786 | 622 | 70.0 s / 11.5 s | 158.5 s (F53) |
| g = 8 | 12 | **12** | 1,920 | 1,152 | 164.4 s / 25.1 s | 387.5 s (F57) |
| g = 9 | 10 | **10** | 3,224 | 1,896 | 305.1 s / 81.3 s | not run (about 66 s per input at F57's rate) |

**Forgeries.** One set per group count, 9 in all, and all rejected:

| forgery | rejection |
|---|---|
| a pruned cover's table replaced by another grouped table | "pruned table not fully excluded" |
| a non-pruned cover marked pruned (with a pruned cover's table) | "pruned table not fully excluded" |
| one pruned entry dropped | "cover neither pruned nor refuted" |

## Reading

* Checking costs about 2.3× less than F17's full check at g = 7 and g = 8,
  because the pruned covers need only set membership tests.
* The worst g = 9 check (81 s) is g9_39. None of its covers is pruned, so
  all 512 kernels are rebuilt and refuted, the same work as F17.
* **F74** extends the certificate with F73's collapsed groups, which would
  halve g9_39's check. It is now unblocked.
