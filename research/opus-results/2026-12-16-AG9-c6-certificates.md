# AG9: Of the 11 C6 timeouts, three get a cheap capacity certificate verified by v4 on the original bytes: the two subset-encoded wphp sources (wphp_3_8, wphp_4_5; 1.1–1.4 s search plus 0.75–0.88 s replay) and a240_k3_n0_1_0 (positive-family Hall set, 1.75 s plus 0.76 s). For subset-encoded holes, a sufficient condition is proved below. The other eight (sinz, bubble, commander, order, adder holes at n = 64) are verified failures within 120 s. Their certificates exist in principle, but the per-hole CDCL capacity proofs cost about 2–3 s per hole: the solved n = 32 siblings take 67–90 s of search and 21–32 s of replay, and sinz / order / adder-4 time out even at n = 32

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AG9.

## Method (`experiments/claude_ag9_c6_certificates.py`)

**Sources.**
* The 11 C6 timeouts of the frozen W6 run.
* For each, the largest solved C6 sibling of the same encoding family and capacity. For the plain wphp sources it is the largest solved plain wphp; for a240 it is a solved a240_k3.

**Route.** AF6's Hall route, unchanged:
1. holes from X60, with AE3's positive-family fallback;
2. per hole, v4's syntactic `subsets` justification when the local clauses are exactly the negated (c+1)-subsets, otherwise a CDCL capacity proof (AE5);
3. a capacitated matching by augmenting paths;
4. the Hall set S / Q;
5. an oracle-cert-4 `capacity_hall` certificate, verified by **verifier v4 on the original bytes**.

Each source runs in its own process with a 120 s CPU cap. Load ≈ 7.

**Results files:** `run.jsonl` `1315f405…`, `run.json` `7aa91237…`.

## Result

`—` = timeout at 120 s.

| W6 id | source | role | membership | frozen portfolio | certificate | search CPU | v4 replay | S / Q / capacity | holes justified by subsets |
|---|---|---|---|---|---|---|---|---|---|
| 02498 | wphp_3_8 | timeout | C6 | timeout | **certified** | 1.14 | 0.75 s, ok | 25 / 8 / 24 | 8 / 8 |
| 02496 | wphp_3_5 | sibling | C6 | certified | certified | 0.45 | 0.04 s, ok | 16 / 5 / 15 | 5 / 5 |
| 02502 | wphp_4_5 | timeout | C6 | timeout | **certified** | 1.42 | 0.88 s, ok | 21 / 5 / 20 | 5 / 5 |
| 02492 | wphp_2_16 | sibling | C6 | certified | certified | 0.93 | 0.54 s, ok | 33 / 16 / 32 | 16 / 16 |
| 02774 | a240_k3_n0_1_0 | timeout | C6 | timeout | **certified** (positive-family holes) | 1.75 | 0.76 s, ok | 43 / 14 / 42 | 1 / 14 |
| 02779 | a240_k3_n1_1_1 | sibling | C6 | certified | no Hall violation (matching complete) | 1.02 | — | — | — |
| 02582 | wphp_sinz_5_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02580 | wphp_sinz_5_32 | sibling | C6 | certified | — | — | — | — | — |
| 02798 | wphp_bubble_3_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02796 | wphp_bubble_3_32 | sibling | C6 | certified | certified | 67.2 | 21.2 s, ok | 97 / 32 / 96 | 0 / 32 |
| 02806 | wphp_bubble_4_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02804 | wphp_bubble_4_32 | sibling | C6 | certified | — | — | — | — | — |
| 02830 | wphp_commander_3_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02828 | wphp_commander_3_32 | sibling | C6 | certified | certified | 74.6 | 29.8 s, ok | 97 / 32 / 96 | 0 / 32 |
| 02838 | wphp_commander_4_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02836 | wphp_commander_4_32 | sibling | C6 | certified | certified | 89.5 | 25.0 s, ok | 129 / 32 / 128 | 0 / 32 |
| 02870 | wphp_order_4_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02868 | wphp_order_4_32 | sibling | C6 | certified | — | — | — | — | — |
| 02894 | wphp_adder_3_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02892 | wphp_adder_3_32 | sibling | C6 | certified | certified | 75.9 | 32.3 s, ok | 97 / 32 / 96 | 0 / 32 |
| 02902 | wphp_adder_4_64 | timeout | C6 | timeout | — | — | — | — | — |
| 02900 | wphp_adder_4_32 | sibling | C6 | certified | — | — | — | — | — |

**The a240 sibling.** a240_k3_n1_1_1 is one of the solved a240_k3 sources. Its holes admit a complete matching, so this route finds no Hall violation and makes no claim about it. The frozen portfolio decided it by other means.

## Sufficient condition, proved for one encoding family (subset-encoded holes)

**Claim.** Suppose a CNF F has all of the following:
* (i) a family P of all-positive clauses (the pigeons);
* (ii) a partition of the remaining clauses into holes h, each with literal set L_h and capacity c_h, such that the local clauses of h are exactly {(¬a₁ ∨ … ∨ ¬a_{c_h+1}) : {a₁, …, a_{c_h+1}} ⊆ L_h};
* (iii) every pigeon literal lies in some L_h;
* (iv) |P| > Σ_h c_h.

Then F is UNSAT. A v4-accepted capacity certificate is constructible, and replayable, in time polynomial in |F|.

**Proof.**
* **Unsatisfiability.** Each pigeon clause needs a true literal, each in some L_h by (iii). Each hole allows at most c_h true literals by (ii). The pigeons' literals are distinct variables (X60 / AE3 take variable-disjoint pigeons), so a model would give |P| ≤ Σ c_h, contradicting (iv).
* **Construction.** By Hall's theorem for capacitated bipartite matching, the augmenting-path search fails at some pigeon. The set S of pigeons it reached and the set Q of holes it reached satisfy Σ_{h∈Q} c_h < |S|. This is O(|P| · |E|) time.
* **Certificate check.** The certificate lists S's pigeon clauses and Q's holes with `subsets: true`. v4 checks that every local clause is a source clause (an index lookup), that the clauses are exactly the negated (c+1)-subsets (a count and membership check), and that the Hall inequality holds. All of this is polynomial.

**Measured.** All four subset-encoded sources (two timeouts, two siblings) are certified in 0.45–1.42 s with replay in 0.04–0.88 s.

## Verified failures and their cause

**The eight encoded families at n = 64**, and sinz / bubble-4 / order / adder-4 even at n = 32, hit no subset holes. The route therefore proves each hole's capacity by CDCL plus trimming: 32 holes cost 67–90 s of search and 21–32 s of replay (v4 RUP-checks every proof).

**This is a cost failure, not an existence failure.** The solved n = 32 siblings show the certificate exists and replays on the original bytes. Since the holes are mutually isomorphic, one proof plus signed references would remove the per-hole factor, as AE7 / AF11 did for totalizers and AE2 for commanders. The bubble family has no RUP-only map to the verifier's counter (AF9), so bubble needs an aligned counter.

**New decision.** a240_k3_n0_1_0, a frozen-run timeout, is certified by the positive-family Hall set in 2.5 s including replay. Together with wphp_3_8 and wphp_4_5 these are three portfolio-relevant gains, provided the Hall route is reached under one clock. AG1 shows this is a routing question.

## Files

* Code: `experiments/claude_ag9_c6_certificates.py`
* Results: `experiments/results/ag9-c6-certificates/run.jsonl`, `run.json`
