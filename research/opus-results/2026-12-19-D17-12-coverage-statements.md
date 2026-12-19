# D17-12 — which "all" statements describe a manifest, and which state a theorem: an index over AG1, AG2, AC17, AR6, AS10 and AT8

Task (todo.md D17-12): index the coverage statements from AG1, AG2, AC17, AR6, AS10 and AT8. For each, quote the
quantifier, give the denominator or the exact theorem hypotheses and the source location, and propose a correction
wherever they differ.

**Result.** 16 quantified statements: 13 about finite manifests, 2 theorems, and 1 interpretive generalisation.

| Kind | Count | Notes |
|---|---|---|
| Manifest statements | 13 | 7 need a sharper denominator or wording; corrections below |
| Theorems | 2 | Langford's classical criterion, quoted in AC17. AT8 relies on AT1's proof for exactness. |
| Interpretive generalisation | 1 | AC17's "generalises exactly as far as …", which is not supported as stated |

The documents themselves are unchanged. The corrections are proposals for the reviewer.

## Index

"M" marks a statement about a finite manifest, "T" a theorem.

| # | doc:line | quantifier as written | kind | denominator / hypotheses | correction proposed |
|---|---|---|---|---|---|
| 1 | AG1:1 (title) | "15 / 41 decided by some arm" | M | the 41 `partition.w6_unresolved` sources; three arms run separately, one 10 s clock each, v11 replay | "decided by at least one of three separately run frozen arms". No single frozen policy decides 15 (best: 13, D17-03), so the 15 is a union of per-arm sets, not a policy's count. |
| 2 | AG1:1 | "every artifact replayed ok" | M | the artifacts returned in AG1's own run: 38 certified arm-calls on 15 sources, plus 2 controls × 3 arms | Add "in this run, at load 5–7". D17-01's repeats at load ≈ 27 show the decided set itself varies, while replay of returned artifacts stays exact. |
| 3 | AG1:8 | "Each sha256 was checked against the original bytes" | M | the 41 sources plus 2 controls | none |
| 4 | AG1:32 | "Wrong answers: none" | M | portfolio column only; the offline z3 UNSAT verdicts are unchecked and not counted | Say "none among replayed artifacts". The 7 z3-only UNSAT verdicts are unverified. |
| 5 | AG1:33 | "decided by all three arms" (controls) | M | 2 controls | none |
| 6 | AG2:16 | "Every membership records one of: …" | M | the `ag2-1` ledger rows written by AG2's rerun: the six flagged C5 memberships and their siblings | none |
| 7 | AG2:50 | "every cell and decision is the same as in AC16" | M | the rerun memberships at 5 s and 60 s; the cell order C2, C4, C5 | "for the rerun memberships". The other 3,570 sources were not rerun. |
| 8 | AG2:54 | "none were found anywhere else" | M | AC16's 3,576-source ledger, scanned for memberships ending at ≥ 4.95 s | "no other membership ended within 0.05 s of the 5 s cap". In AC16's format a cap is otherwise indistinguishable from a decline (AG2's own defect), so caps that ended earlier cannot be excluded. |
| 9 | AC17:11 | "SAT iff n ≡ 0, 3 (mod 4)" | **T** | the classical theorem for Langford pairs L(2, n) | none; it is used for truth labels |
| 10 | AC17:24 | "Langford: 12 / 12 decided by every arm, all correct" | M | n = 5–16, one blinded presentation each, 3 arms, 10 s | Add the size range "n = 5–16, one signed presentation each". |
| 11 | AC17:33 | "XOR pebbling: 7 / 12 decided by every arm (the same 7)" | M | pyramid heights from the manifest, SAT and UNSAT members, 3 arms | none |
| 12 | AC17:51 | "The frozen union generalises to these untouched lineages exactly as far as its generic routes reach" | interpretive | — | Replace with "on these 24 sources no structural route fired, and every decision came from CDCL, v67, w8 or probSAT". The original reads as an all-size statement that the 24-source finite panel does not support. |
| 13 | AR6:15 | "Losses: none stable" | M | AQ6's 134 sources. Only first-run disagreements were repeated (×2 per arm); first-run agreements are unrepeated. | "no stable loss among first-run disagreements". D17-08's reconciliation counts stable, alternating and unrepeated rows separately. |
| 14 | AR6:44 | "all others: 106 / 85 / 85" | M | the 106 sources outside AK12, AN11 and AP4, first run only | Add "first run". The review rerun showed per-host variation for one candidate-only decision. |
| 15 | AS10:4, 12 | "every panel source over 100k clauses" | M | AQ6's 134 sources plus AQ8's separately generated magic order 6. Six byte strings, including alias `magic6` (D17-09). | "all six sources over 100k clauses among AQ6's 134 and AQ8's order-6 source". Other panels (AS1's boards up to 713k clauses) were not included. |
| 16 | AT8:13 | "Every model is checked on every clause"; "the same boards as AS2 run 5–13× faster" | M (+T for exactness) | 14 boards: n ∈ {4, 6, 8, 9, 10, 11, 12} × k ∈ {0, 1}. Exactness of "no solution" rests on AT1's proof (sound propagation plus exhaustive branching). | "5–13× faster" holds for n = 6–10; n = 4 is unchanged (≤ 5 ms). Cite AT1 for exactness. |

## Conclusion

Most "all" / "every" / "none" statements in these six documents are correct for their finite manifests but leave the denominator implicit. Seven need a sharper denominator or wording (#1, 2, 4, 7, 8, 13, 15), and #12 should be withdrawn as stated. The only theorems are Langford's criterion (#9) and the completeness argument behind AT8's exactness (via AT1). Neither is a coverage claim about the union.
