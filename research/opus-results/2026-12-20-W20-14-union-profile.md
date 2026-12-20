# W20-14 — on AS9 n = 11 k = 1 the union spends 7.0 s in w8 (1.5 s) and v67 (4.5 s) slices after 0.9 s of gates, leaving about 3 s for its CDCL fallback against V89's 3.84 s. On Langford n = 36 CDCL is left 1.3 s. Neither source passes the cdcl_first prefilter

> **Correction (December 20, Y20-02):** `p0` and `prefilter` are **not** cdcl_first's entry tests. They are v7j's pigeon-family tests in front of the capacity construction (`X56.p0`: a clause-length class of size c ≡ 1 mod L; `X47.prefilter`: pigeon family and connectivity). cdcl_first's own entry is X257's `threshold_3cnf`: every clause of length 3, and clauses ≥ 4.1 × variables. Both sources fail it, since they are exactly-one encodings (AS9: 26,961 binary + 363 clauses of length 11; Langford n = 36: 151,762 binary + long at-least-one clauses), so cdcl_first never applies to them. The profile and the stage times below are unaffected.

Task (todo.md W20-14): where does v7k23's 10 s go on AS9 n = 11 k = 1, which V89 alone refutes in 3.84 s (V20-14)? Report a stage-by-stage CPU profile of the union on that source, and the stage that crowds out CDCL. Langford n = 36 (W20-12: V89 alone 0.59 s, v7k23 timeout) is profiled alongside.

## Method (`experiments/claude_w20_14_union_profile.py`, frozen before the run in `2b69d1d17`)

v7k23's worker (the `one` entry of `claude_x257_cdcl_first`) ran under a 10 s CPU RLIMIT, as `AE6.call` does, three times per source. The event stream was kept: every attempt with its own CPU and the cumulative CPU at emission. Load was about 25.

## Profiles (three runs each; they agree within 0.05 s)

| Stage (in order) | AS9 n = 11 k = 1 (01a1c56c…) | Langford n = 36 (f8c8690a…) |
|---|---|---|
| reading + first detectors (ordering_detect10, drop_pred_direct16) | ends at 0.71–0.73 s | ends at 1.20–1.30 s |
| family_gate, hall_gate (none) | 0.04 s | 0.56 s |
| drop_pred_direct, ordering_detect, sat_shape_gate, transcript_gate (none) | until 0.89–0.95 s | until 2.34–2.37 s |
| cdcl_first entry: `p0` / `prefilter` | **p0 declined** | **p0 passed, prefilter declined** (0.17 s) |
| **w8 slice** | **1.51 s, slice exhausted** | **1.57 s, slice exhausted** |
| **v67 slice** | **4.53 s, slice exhausted** (ends at 6.96–7.01 s) | **4.53 s, slice exhausted** (ends at 8.71–8.78 s) |
| final CDCL fallback | about 3.0 s left, killed at the 10 s RLIMIT | about 1.2–1.3 s left, killed at the 10 s RLIMIT |

**The stage that crowds out CDCL is v67's 4.5 s slice, then w8's 1.5 s.** Neither fires on these sources: v67 and w8 run their full slices with no result. On both sources the cdcl_first path, which would run CDCL early, is declined by its entry tests:

- AS9: `p0` declines.
- Langford: `prefilter` declines.

**Why the remaining time does not suffice.**

- **AS9:** V89 needs 3.84 s of pure CDCL CPU (U19-15), more than the about 3 s left, before counting the fallback's own setup.
- **Langford n = 36:** V89 needs only 0.59 s of CDCL, but on a 151,870-clause encoding the fallback's parse and setup, repeated after the 2.4 s of gates, do not fit in the 1.3 s left. That per-stage setup cost was not separated here.

**Answer.**

- **AS9 n = 11 k = 1:** the union spends 7 s in two structural slices that do not fire (v67 4.53 s, w8 1.51 s) after 0.9 s of gates. Its CDCL fallback gets about 3 s, less than the 3.84 s V89 needs.
- **Langford n = 36:** the same two slices run after 2.4 s of gates on a large encoding, leaving the fallback about 1.3 s.

Making either source pass cdcl_first's entry tests would decide it, as would shortening v67's slice when its structural precondition does not hold. Those changes were not tested here; W20-13's slot-placement question is the same kind of change.

Results: `experiments/results/w20-14-union-profile/run.json`.
