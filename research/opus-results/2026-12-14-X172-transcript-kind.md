# X172: a verifier kind for mod-q row-operation transcripts (verifier v7, `transcript_modq`) accepts all 170 transcripts of AA9 / X144 / X147 / X155 / X161 and rejects all 1,190 tampered ones (≤ 0.93 s per check); the policy v7k11t certifies 40 / 40 fresh Tseitin mod 2 / 3 / 5 sources vs v7k11's 20, with no stable change on W6

Written by Opus (Claude Opus 5.5) on 2026-12-14 for todo.md task X172.

## The kind (`verifier/verify_certificate_v7.py`, new; v1–v6 unchanged)

Format `oracle-cert-7`, kind `transcript_modq`. Other formats are delegated to v6 unchanged. A certificate has q (2..64), cells and groups.

**Cells** are Z_q-valued quantities encoded by source literals. In every model each cell has exactly one value, and cells use pairwise disjoint variables.

| cell kind | patterns | the source must contain |
|---|---|---|
| `onehot` | q single literals on distinct variables | the at-least-one clause and every pairwise exclusion |
| `bits` | q full assignments of one variable set (≤ 4 variables) | a clause excluding every other assignment |

**Groups:** each group gives cited cells, integer coefficients, a constant, a multiplier, and cited source clauses. Every value tuple violating Σ a·x = c (mod q) must falsify some cited clause under the cells' assignment, so the cited clauses imply the equation (q^|cells| ≤ 6,561).

**Conclusion:** the multiplier-weighted sum must have every cell coefficient 0 and a nonzero constant. That is 0 = nonzero, valid for every modulus.

**Fast path:** for each violating tuple, the verifier first looks up the cited clause that negates exactly the tuple's defining literals, and falls back to the full scan only when it is absent. This brought the largest mod-5 checks from 23.6 s to 0.58–0.93 s and changes nothing about acceptance.

**Relation to v1:** v1's `linear_modq` (V107) covers one-hot cells with vertex terms. This kind adds bit-pattern cells (the compact encodings) and unifies the five transcript formats.

## Part 1: transcripts as certificates (`experiments/claude_x172_transcript_kind.py`; `run.jsonl` `20bff7e2…`, `run.json` `8634d54e…`; verifier `a3b8e613…`)

Emitters translate each experiment's recovered transcript into this format, on the experiment's own grid and seeds (byte-identical CNFs):

| family | cells | UNSAT inputs | certificates | v7 accepted | own checker | wrong | max check | max bytes |
|---|---|---|---|---|---|---|---|---|
| AA9 (q = 2) | bits (¬v, v) | 37 | 37 | 37 | 37 | 0 | 0.03 s | 90 KB |
| X144 (q = 3) | one-hot | 37 | 37 | 37 | 37 | 0 | 0.08 s | 162 KB |
| X147 (q = 3, 5) | one-hot | 41 | 41 | 41 | 41 | 0 | 0.56 s | 1.2 MB |
| X155 (q = 3) | 2-bit patterns | 29 | 29 | 29 | 29 | 0 | 0.05 s | 158 KB |
| X161 (q = 5) | 3-bit patterns | 26 | 26 | 26 | 26 | 0 | 0.93 s | 2.4 MB |

**Tamper suite:** seven per certificate. **1,190 / 1,190 rejected.**

* multiplier changed to another residue;
* one coefficient changed;
* the constant changed;
* one cited clause dropped;
* one cited clause replaced by a non-source clause;
* two patterns of a cited cell swapped;
* one group removed.

The first run's multiplier tamper (m → m + 2) was a no-op mod 2, so 37 "accepted" tampers were valid certificates; corrected to m → m + 1 mod q.

## Part 2: the policy candidate (`experiments/claude_x172_policy.py`)

**v7k11t** = gate → emitter in a 6 s slice → v7 verification → otherwise v7k11 (= v7k6 without a class cache) on the same 10 s clock.

**Gates** (structural; none above 40,000 clauses):

* **parity:** ≥ 10 complete parity groups over ≤ 6 variables covering ≥ 90 % of the clauses;
* **one-hot q = 3 / 5:** ≥ 10 one-hot sets;
* **pairs:** ≥ 10 disjoint binary forbid clauses covering ≥ 90 % of the other clauses;
* **triples:** ≥ 10 X161 triples.

On the 198 experiment inputs the gates classify every family correctly.

**First run (kept in `first_policy_run/`):** W6 −2. `v47_d12_20_0` and `v47_d12_40_0` are SAT parity systems with 12-variable equations. Their recovery declined only after 6.5–7.0 s, and v67 then no longer fit. Gate CPU was up to 2.2 s on W6's largest pigeon formulas, enough to push five sources near the clock over 10 s.

**Fixes:**

* parity groups capped at 6 variables (v47 / tseitin_d8 are left to v67, which is faster on them);
* no gate above 40,000 clauses (the largest gate hit, in W6 or fresh, has 33,860).

After the fixes: 271 W6 gate hits, gate CPU ≤ 0.25 s per source, 51.8 s in total over W6 (`w6_gates.json` `8b7373b9…`).

**Fresh Tseitin** (each experiment's generator, new seeds `x172p:<fam>:<n>:<s>:<kind>`, verbatim and rowequiv, 40 UNSAT; `policy.jsonl` `a31b00e1…`, `policy.json` `434af9c4…`):

| family | sizes | v7k11t | v7k11 |
|---|---|---|---|
| AA9 parity | n = 100, 400 | 8 / 8 | 8 / 8 |
| X144 one-hot mod 3 | n = 40, 100 | 8 / 8 | 8 / 8 |
| X147 one-hot mod 5 | n = 20, 40 | 8 / 8 | 4 / 8 |
| X155 2-bit mod 3 | n = 40, 60 | 8 / 8 | **0 / 8** |
| X161 3-bit mod 5 | n = 20, 30 | 8 / 8 | **0 / 8** |
| all | | **40 / 40** | 20 / 40 |

The transcript route's total CPU per certified source is ≤ 2.8 s. There are 0 wrong and 0 rejected.

**W6 gate hits (paired):** 268 = 268 of 271, with no changed verdict.

**All of W6** (v7k11t, 3 jobs, against X175's recorded v7k11 rows; `w6_full.jsonl` `870dd125…`, `w6_full.json` `1eab41a5…`, `w6_replay.jsonl` `cc0976ec…`):

* 3,457 vs 3,437 in the first run, with 20 v7k11t-only and 0 v7k11-only.
* In the replays **v7k11 also certifies all 20, twice each.** They are large `wphp_*_64` (which the gate does not even inspect), `a*_k3`, `sat_*`, `sched_2_200` and `complete_16`: clock-edge differences against a run made on another day.
* **Stable difference: +0 −0.**
* 99 W6 sources are certified by the transcript route itself (all also certified by v7k11). 0 wrong, 0 rejected / errors.

## Consequence

* **The mod-q transcripts are now verifier-checked certificates rather than experiment-checked ones.** The tamper suite and the experiments' own checkers agree on all 170.
* **v7k11t gains the compact-encoding and rewritten mod-5 Tseitin families** that the portfolio does not certify (20 / 20 fresh), with no W6 loss.
* **Proposed as the next baseline for review:** v7k11t, i.e. v7k11 + the transcript route + verifier v7.
* **AB12** (stress the dispatch with symmetric / malformed / composite-modulus / shared-interface cells) is the natural next check of this kind.

## Files

* Verifier: `verifier/verify_certificate_v7.py`
* Code: `experiments/claude_x172_transcript_kind.py`, `experiments/claude_x172_policy.py`
* Results: `experiments/results/x172-transcript-kind/` (`run.*`, `policy.*`, `w6_gates.json`, `w6_full.*`, `w6_replay.jsonl`, `first_policy_run/`)
