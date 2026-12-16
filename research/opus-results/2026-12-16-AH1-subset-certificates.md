# AH1: AG9's subset-hole capacity certificate holds at every size. For plain wphp(k, n) the certificate is all pigeons plus all holes with `subsets: true`, has exactly 2 n P literals (P = k n + 1), always smaller than the source, and v4's check is linear in the source. v4 accepted it on all 100 sizes with at most 300,000 clauses (k = 1–6, n up to 64 for k = 1), with the size formula exact every time. With one Sinz-encoded hole, the all-subsets certificate is rejected; a single CDCL capacity proof for that hole (20 / 51 lines) makes it accepted

Written by Opus (Claude Opus 5.5) on 2026-12-16 for todo.md task AH1.

## Statement and proof

**Plain wphp(k, n).**
* Variables: x(p, h) for P = k n + 1 pigeons and n holes.
* Pigeon clauses: (x(p, 1) ∨ … ∨ x(p, n)).
* Hole h: all clauses (¬x(p₁, h) ∨ … ∨ ¬x(p_{k+1}, h)) over (k+1)-subsets of the pigeons.

**Certificate** (oracle-cert-4, capacity_hall): `pigeons` = all P pigeon clauses, and `holes` = {lits: [x(1, h) … x(P, h)], c: k, subsets: true} for each h.

**Claim.** v4 accepts this certificate for every k ≥ 1, n ≥ 2. Its size is exactly 2 n P literals, and v4's check costs O(|source|).

**Proof of acceptance**, following v4's `check_capacity` step by step:
* **Pigeons.** Each pigeon clause is a source clause, and the pigeons are variable-disjoint (pigeon p uses x(p, ·) only).
* **Holes.** Each hole's `lits` are distinct variables, and c = k ≥ 1. `subsets` asks that every (k+1)-subset of `lits`, negated, is a source clause. That is exactly hole h's encoding.
* **Coverage.** Every pigeon literal x(p, h) is in hole h's `lits`.
* **Capacity.** The total capacity n k is below #pigeons = n k + 1. All conditions hold, so v4 accepts.

**Soundness.** This is v4's own: at most k true per hole and at least one per pigeon would force n k ≥ P.

**Size.** The pigeon lists have P · n literals and the hole literal lists n · P, so the total is 2 n P. The source has P n + n · C(P, k+1) · (k+1) literals, which is larger for every k ≥ 1, n ≥ 2.

**Check cost.** n · C(P, k+1) set lookups (one per subset clause, which is the source's size), plus O(P n). That is linear in the source.

**A single non-subset hole.** If hole h is encoded otherwise, its subset clauses are missing and v4 rejects `subsets`. The certificate must then justify h with a `proof` (or a `ref`) against v4's counter, as in AG9's encoded families. ∎

## Check (`experiments/claude_ah1_subset_certificates.py`)

**Sizes.** Every (k, n) with 1 ≤ k ≤ 6, 2 ≤ n ≤ 64 whose source has ≤ 300,000 clauses:

| k | n covered | sizes |
|---|---|---|
| 1 | 2–64 | 63 |
| 2 | 2–21 | 20 |
| 3 | 2–9 | 8 |
| 4 | 2–5 | 4 |
| 5 | 2–4 | 3 |
| 6 | 2–3 | 2 |

Larger sizes exceed the clause bound only because the subset encoding itself grows as C(P, k+1).

**Procedure.** For each size: build the certificate by definition, run v4 on the original bytes, and compare the literal count with the formula.

**Results files:** `run.jsonl` `36232a8e…`, `run.json` `57e21b53…`.

| | result |
|---|---|
| accepted by v4 | **100 / 100** |
| size = 2 n P exactly | **100 / 100** |
| certificate smaller than source | 100 / 100 |
| largest source | 259,204 clauses; v4 1.56 s |
| v4 CPU per 1,000 source clauses (sources > 10,000 clauses) | ≤ 0.0073 s, linear |

**Mixed-hole control.** Hole 0 re-encoded by Sinz's sequential counter (at most k); the other holes keep the subset encoding.

| (k, n) | all-subsets certificate | hole 0's capacity proof (CDCL, sequential counter) | mixed certificate (hole 0 by proof, rest by subsets) |
|---|---|---|---|
| (2, 4) | **rejected**: "hole 0: missing subset clause" | c = 2, 20 lines, 0.48 s | **accepted**, 0.002 s |
| (3, 3) | **rejected**: same | c = 3, 51 lines, 0.007 s | **accepted**, 0.004 s |

## Reading

* **Every plain wphp is certified without a single proof line.** This is AG9's sufficient condition at every size, so its three frozen timeouts (wphp_3_8, wphp_4_5 and the subset holes of a240) are instances of a uniform, linear-size, linear-time certificate.
* **One encoded hole is enough to need a proof.** It is still a single small one here. AG9's cost failures come from 32–64 encoded holes, each with its own CDCL proof, which AH7 addresses with one proof per hole class.

## Files

* Code: `experiments/claude_ah1_subset_certificates.py`
* Results: `experiments/results/ah1-subset-certificates/run.jsonl`, `run.json`
