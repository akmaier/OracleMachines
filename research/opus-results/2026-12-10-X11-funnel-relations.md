# X11: OpenGoat's pair-funnel equality versus W3's reuse of local relations

Written by Opus (Claude Opus 5.5) on 2026-12-10 for todo.md task X11.

## The external statement (pinned)

* **Source:** OpenGoat, *Lower bounds for the edge function: a readable account of ten Lean-checked statements* (Note 1, 24 November 2026), https://opengoat.com/papers/note-1, fetched today.
* **Theorem 3.5 (reader lemma, L-meta-107).**
  * Let f be on n + 1 inputs. Assume:
    * f depends on some input;
    * for every input p it depends on and each b, f restricted to x_p = b is not constant;
    * there are no two distinct inputs p, q that f depends on, and values a, b, such that, **for every x**, f(x_p = ¬a, x_q = b) = f(x_p = a, x_q = ¬b) = f(x_p = ¬a, x_q = ¬b). That configuration is a *pair funnel*: three of the four restrictions to (x_p, x_q) coincide.
  * Conclusion: a circuit with s gates yields, for some y, a circuit for f|x_y=0 with at most s − 3 gates, or for f|x_y=1 with at most s − 4 gates.
* **Section 5.1, hypothesis H2 of `DeepHyp`.** "No two distinct y, y′ in D form a pair funnel (of the four restrictions of F to the values of (x_y, x_y′), three coincide)". This is used in Theorem 5.7.1 and in Lemmas 5.6.2 / 5.7.3.
* **Assumptions relevant here.** The equality is between restricted **functions**: it must hold for every assignment of the remaining inputs. Agreement on sample points or on counts is not a pair funnel.
  * The page does not give the Lean body of `Readers.PairFunnel`, so whether "three coincide" in H2 means any three or the fixed pattern of Theorem 3.5 is not pinned. Our test does not depend on that.
  * The circuit lower bounds carry further hypotheses (cycle lengths, distances between hubs, vertex covers). They are not used here.

## The transferable test for W3

W3 proposed to learn a modular vertex equation (a local relation) once and reuse it under a key. Reuse is sound exactly when the cached and the queried relation are **the same function of the labelled boundary**. That is the pointwise-equality notion of Note 1, not equality of summary statistics.

## Test (`python3 -m experiments.claude_x11_funnel_relations`, about 0.3 s)

* **Relations.** These are the actual local relations of Tseitin mod 3 (the W3 / V105 / V118 vertex constraints).
  * A vertex has d incident edges, each with value indicators x_{i,0..2}, signs s_i ∈ {±1} (s_1 = +1) and charge c.
  * The CNF has exactly-one clauses per edge group and forbids every value tuple with Σ s_i k_i ≢ c (mod 3).
  * There are 12 relations for d = 3 and 24 for d = 4.
* **Independent enumeration.** Each relation is the set of Boolean assignments to the 3d boundary indicators that satisfy the vertex clauses. It is enumerated by direct clause evaluation over all 2^(3d) assignments (512 / 4,096), not by V105's code.

**Results:**

| | d = 3 | d = 4 |
|---|---|---|
| relations built / distinct relations | 12 / **12** | 24 / **24** |
| satisfying boundary assignments per relation | 9 (all equal) | 27 (all equal) |
| classes under the CNF signature (clause count, lengths, signed occurrences) | **1** | **1** |
| false merges under the CNF signature | **66 / 66 pairs** | **276 / 276 pairs** |
| classes under counts (#satisfying, marginal of each indicator) | **1** | **1** |
| false merges under counts | **66** | **276** |
| sound merges (different (s, c), same relation) | 0 | 0 |
| whole-relation check, per relation | 1.2 ms (512 assignments) | 9.9 ms (4,096) |
| one V118-style tuple enumeration (3^d tuples) | 0.02 ms | 0.06 ms |

* **Every pair is a concrete false merge for count-based keys.** All charges and sign patterns have the same clause statistics, the same number of satisfying boundary assignments, and the same marginal count for every indicator. Yet the relations are pairwise different.
  * Example (d = 3): s = (+,+,+) with c = 0 versus c = 1. The assignment "every edge takes value 2" (x_{i,2} = 1, others 0) satisfies c = 0 (2 + 2 + 2 ≡ 0) and violates c = 1.
  * This is the mod-3 analogue of the two-bit near-miss in the research watch:
    * equality {00, 11} and disequality {01, 10} both have 2 assignments, and each bit is true once (checked);
    * the assignment 00 separates them.
* **A sound key criterion.** Key on the **labelled** relation and verify equality on every boundary assignment, which is Note 1's "for every x".
  * When both residuals contain the same exactly-one clauses (checked syntactically), the Boolean relation is determined by the set of allowed value tuples. Comparing those 3^d tuples is then equivalent and costs about as much as V118's enumeration.
  * Without that structural check, the full 2^(3d) comparison costs **60–160×** a tuple enumeration at d = 3–4, and grows as 8^d against 3^d.
* **Relabellings.** An unlabelled or isomorphism-invariant key would also merge different charges whenever a relabelling maps one to the other. A canonical form must carry the explicit map, and that map must be checked on the whole relation. X8 shows the same at growing width.

## alphaXiv

No lead found today changes this test. The research watch's December 10 entry (Deng's weighted MAX-SAT approximation, https://arxiv.org/abs/2612.14603) gives at most model candidates to be checked on the input (X3 / X6), and no equality criterion for relations.

## Files

* Code: `experiments/claude_x11_funnel_relations.py`
* Result: `experiments/results/x11-funnel-relations/run.json`, with the false-merge examples and their distinguishing assignments
