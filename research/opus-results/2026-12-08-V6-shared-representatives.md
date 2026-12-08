# V6: which residual formulas may share a representative

Written by Opus (Claude Opus 5.5), 2026-12-08, for todo.md task V6.

* **Base revision:** `8d38a81d`.
* **Replay command (~16 CPU s):** `python3 -m experiments.claude_v6_shared_representatives`
* **Code:** [`experiments/claude_v6_shared_representatives.py`](../../experiments/claude_v6_shared_representatives.py).
* **Output:** [`run.json`](../../experiments/results/claude-v6-shared-representatives/run.json).

## Setting

* **Objects.** A residual formula F (a component under a partial
  assignment) has a visible boundary B, |B| = w, and internal variables I,
  |I| = k.
* **Visible boundary relation.** Rel(F) = { β ∈ {0,1}^B : F|β is
  satisfiable }.
* **What sharing requires.** For a representative G to stand in for F, two
  things must hold:
  * **(a) answers.** Every boundary query answered from G is right for F.
  * **(b) lift.** A model of G for β is turned into a model of F with the
    same boundary value by a map the key supplies, without further search.
* **Boundary maps.** When B is renamed by a signed map π, Rel is
  transported through π.

## Criteria (all sizes)

**Theorem 1 (exact criterion for answers).** G answers every boundary query
correctly for F under the boundary map π if and only if
Rel(F) = π⁻¹(Rel(G)).

*Proof.*
* If some β lies in exactly one of the two sets, the query β gets the wrong
  answer.
* If the sets are equal, every answer agrees by definition. ∎

**Theorem 2 (equal Rel does not give a lift).** Rel(F) = Rel(G) does not
imply that G's model for β, restricted or extended by any fixed rule,
satisfies F.

*Proof.* Take a counterexample from the census. At w = 1, k = 1 the rule
"copy G's internal values, set F's extra variables false" fails on 36 of 84
(member, β) pairs. Under the exact key a lift therefore needs:
* one SAT call on F|β per query (NP in general); or
* a stored witness table of up to 2^w models of F. ∎

**Theorem 3 (signed renaming is sufficient for both).** Suppose a signed
renaming φ of variables satisfies:
* φ restricted to B is π (π = id when the boundary is fixed);
* φ(F) = G as clause sets.

Then Rel(F) = π⁻¹(Rel(G)), and a ↦ a ∘ φ maps the models of G onto the
models of F with transported boundary values.

*Proof.*
* φ is a bijection on literals that commutes with negation, so it maps
  clauses to clauses and satisfaction to satisfaction.
* The map on assignments is therefore a bijection between models.
* It acts on B exactly as π. ∎

**Theorem 3 is not necessary.**
* For example, {(x₁)} with k = 0 and {(x₁ ∨ y), (x₁ ∨ ¬y)} with k = 1 have
  equal Rel but are not renamings of each other.
* At w = 2, k = 2 the renaming key has 6,757 classes, while the exact key
  has 16.

**Theorem 4 (counts and samples are not sufficient).**

* *Equal model counts.* Flipping the sign of one boundary variable
  preserves the count but changes Rel unless Rel is symmetric in that
  variable. Minimal false merge: (x₁) against (¬x₁).
* *Equal |Rel|.* The same pair is a false merge.
* *Agreement on a sample of boundary values.*
  * Let the sample miss some value β*. Let C* be the one clause over B that
    only β* falsifies.
  * Then {C*} and ∅ agree on every sampled value but differ at β*.
  * So a sample key is sound if and only if the sample is all of {0,1}^B,
    which makes it the exact key of Theorem 1.
  * Minimal false merges: ∅ against (¬x₁), for both the all-but-one sample
    and the single-value sample. ∎

## Exhaustive census

**Scope.** w ∈ {1, 2} and k ∈ {0, 1, 2}. Every set of at most 3
non-tautological clauses of width 1–3 over B ∪ I is included, and every Rel
is computed from the complete truth table.

**Columns.** Each cell gives classes / false-merge classes. The lift column
counts pushed-forward models of the class representative that fail on a
member; it is 0 only when every lift succeeds and the pushed boundary values
equal Rel(F) exactly.

| w, k | objects | count | \|Rel\| | sample (all but one) | sample (one) | renaming, B fixed | renaming, B mapped | exact Rel |
|---|---:|---|---|---|---|---|---|---|
| 1, 0 | 4 | 3 / 1 | 3 / 1 | 2 / 2 | 2 / 2 | 4 / **0** | 3 / **0** | 4 / 0 |
| 1, 1 | 93 | 5 / 2 | 3 / 1 | 2 / 2 | 2 / 2 | 53 / **0** | 31 / **0** | 4 / 0 |
| 1, 2 | 2,952 | 9 / 4 | 3 / 1 | 2 / 2 | 2 / 2 | 462 / **0** | 253 / **0** | 4 / 0 |
| 2, 0 | 93 | 5 / 3 | 5 / 3 | 8 / 8 | 2 / 2 | 93 / **0** | 19 / **0** | 16 / 0 |
| 2, 1 | 2,952 | 9 / 6 | 5 / 3 | 8 / 8 | 2 / 2 | 1,563 / **0** | 253 / **0** | 16 / 0 |
| 2, 2 | 43,745 | 15 / 11 | 5 / 3 | 8 / 8 | 2 / 2 | 6,757 / **0** | 1,097 / **0** | 16 / 0 |

**Lifts checked.**

| key | (member, model) lifts checked | failures |
|---|---:|---:|
| renaming, B fixed | 129,390 | **0** |
| renaming, B mapped | 150,376 | **0** |
| exact Rel, fixed copy rule | 154,708 | 64,192 |

The renaming keys also reproduce Rel(F) exactly in every class.

**False merges.**
* Equal counts put 43,316 of 43,745 objects into false-merge classes at
  w = 2, k = 2.
* Every sample key that misses a value merges falsely in every class, as
  Theorem 4 predicts.

## Costs

The input has size m (literals), boundary width w and k internal variables.

| key | recognition | mapping | verification of a claimed merge | sound for (a) | gives (b) |
|---|---|---|---|---|---|
| count | #SAT (#P-hard; here 2^(w+k) truth table) | – | #SAT | no | no |
| sampled (s values) | s SAT calls | – | s SAT calls | only if s = 2^w | no |
| exact Rel | 2^w SAT calls | none (B fixed) or π | 2^w SAT + 2^w UNSAT checks | **yes** | needs SAT per β or 2^w stored witnesses |
| renaming, B fixed | canonical labeling with B individualized (GI-hard in general; here k!·2^k tries) | O(m) | O(m log m): apply φ, compare clause sets | **yes** | **yes**, O(m) |
| renaming, B mapped | as above × w!·2^w boundary maps (or B as one colour class) | O(m) | O(m log m) | **yes** (transported) | **yes**, O(m) |

**Measured key cost** at w = 2, k = 2 on 43,745 objects, excluding the
shared truth tables:
* renaming with B fixed: 1.35 s;
* renaming with B mapped: 12.07 s;
* each truth-table key: ≤ 0.03 s.

## Reading

* **The safe, cheaply verifiable rule is Theorem 3.**
  * Merge only when an explicit signed renaming (fixed or mapped on B) sends
    one clause set onto the other.
  * Ship φ with the merge. A checker verifies φ(F) = G in O(m log m) and
    lifts models through φ.
  * R1/B2's component reuse is an instance of this rule: an unsigned
    bijection with B fixed, verified by comparing mapped clause sets.
* **Exact-Rel merges are correct for answers but need search to lift.** A
  certificate that uses them must carry Rel (2^w rows, each with its own
  checked reason, as V1's checker enforces) and witnesses for SAT lifts.
* **Count and sample keys must not be used as merge criteria.** Single
  literals already defeat them.
* **Scope.** F85's class representatives merge covers by a strong-lane
  signature, not by Rel or by renaming. Their soundness rests on locality
  (F81) and on the checker rebuilding every representative kernel. A
  source-level proof of those merges is V5's task, and this criterion gives
  its target: each merge should come with an explicit renaming, or with
  Rel equality checked row by row.
