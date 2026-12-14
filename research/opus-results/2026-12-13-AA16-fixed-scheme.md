# AA16: one fixed recursive scheme decides and certifies every member of an exactly recognised infinite domain (Y11's table chains) in polynomial time; the excluded families grow; extending it to every CNF fails at the certificate's proof system

Written by Opus (Claude Opus 5.5) on 2026-12-13 for todo.md task AA16.

**December 14 review.** The member-only bounds below do not bound the current recognizer on arbitrary rejected inputs. On s+1 unit clauses an admissible width-s candidate forces reconstruction of at least s + 2s·2^s clauses before rejection. The compact adder proof route also progressed after this submission. [Independent review and counterexample](2026-12-14-daily-review.md)

## Domain, recognition and scheme (`experiments/claude_aa16_fixed_scheme.py`; Y11 / AA5 code unchanged)

* **Domain D** = { Y11.build(s, t, R) : s, t ≥ 1, R ⊆ {0, …, 2^s − 1} }: Y11's chain of t truth-table gadgets out = in + 1 + c (mod 2^s), as clause lists in Y11's numbering, with any clause order.
* **Recognizer.** For each s with n = (t + 1)·s + t (n = number of variables, t ≥ 1) and the start units ¬x₁, …, ¬x_s present:
  * read R off the width-s clauses over x_t's variables;
  * rebuild Y11.build(s, t, R);
  * accept iff the clause multisets are equal.

  It is **exact both ways by construction.** An accepted input is literally a rebuilt member. A member is always accepted, since (s, t, R) are read off the input and the rebuild is deterministic.
  * **Cost:** at most one rebuild per divisor candidate of n, each O(N log N).
* **Scheme (fixed, the same for every member):**
  * **Reachable sets:** AA5's direct successor enumeration by unit propagation on each layer's original clauses gives S₀ … S_t.
  * **SAT:** a model is glued backwards along the successor links and checked against every clause.
  * **UNSAT:** Y11's lemma chain ¬[x_j = w] for w ∉ S_j, with prefix resolution over the separator bits, is checked by `verify_certificate.check_rup` on the input.
* **Correctness for all s and t:** the Y11 / AA5 induction, S_j = { v : prefix G_j restricted to x_j = v is SAT }, gives both verdicts and the validity of every lemma.
* **Results file:** `run.json` sha256 `009adc00…f951`.

## Measured (51 members: s = 1–5; t ∈ {1, s, 2s}, plus 3s for s ≤ 3; R = reachable minus an endpoint, R = reachable, and a seeded random R)

* **All 51 recognised; all 51 verdicts equal the closed form** (29 SAT, 22 UNSAT). Every SAT model and every UNSAT lemma chain is accepted by the checker.
* **Cost against input size N (clauses), up to N = 3,221:**

  | | max | log–log slope vs N |
  |---|---|---|
  | recognition | 18 ms | — |
  | decision (enumeration + certificate construction) | 74 ms | 1.2 |
  | certificate lines | 16,096 | 1.34 |
  | RUP check | 0.71 s | 1.76 |

* **Bound for all members:**
  * the table encoding has N = Θ(t·s·2^s) clauses;
  * the lemma chain has ≤ t·(2^s + 2^s − 1)·2^s + 2^s = O(t·4^s) ≤ O(N·2^s) ≤ O(N²) lines;
  * each RUP check is O(N·s), so checking is O(N³·s);
  * the enumeration is O(N²·s) (AA5).

  So **decision and certificate are polynomial in the input on all of D.**

## Exactness controls: perturbed members

| perturbation | rejected | accepted | what the accepted inputs are |
|---|---|---|---|
| one clause dropped | 48 | 3 | members G(s, t, R′), an end clause removed |
| one literal flipped | 48 | 3 | members G(s, t, R′), an end clause changed into another |
| one random clause added | 50 | 1 | the added clause equals an end clause, so a member G(s, t, R ∪ {r}) |
| variables renamed | **51** | 0 | — |
| AA5's adder encoding | 42 | 9 | all s = 1, where the adder CNF is identical to the table CNF |

Every accepted input was re-checked: it is a member, its rebuild is equal, and the scheme's answer applies to it. **No non-member was accepted.**

## Growing excluded families

* **Renamed members.** These are the same formulas up to a variable permutation, so they have the same semantics and are equally easy. There are up to n!·2^n presentations per member, and all were rejected (51 / 51). The recognizer is presentation-bound: D is syntactic, as the task asks, and renaming leaves it.
* **Adder chains for s ≥ 2** (AA5, N = Θ(t·s)), all rejected. On this family the same enumeration still decides in polynomial time (AA5). The lemma chain, however, has Θ(t·4^s) lines, which is exponential in N once s ≫ log t. So the fixed scheme's certificate is not polynomial there.

## The precise missing step for every CNF

* **The decision part generalises** to any CNF presented as a layered chain, provided its reachable separator sets have polynomial size. Without that bound it becomes SAT itself.
* **The certificate part is where a single scheme must fail on every CNF.** Each step of the lemma chain is RUP over the input clauses with no new variables, so the certificate is a resolution refutation of polynomially related size. Resolution has exponential lower bounds on families that are syntactically recognisable too:
  * pigeonhole formulas (Haken 1985);
  * Tseitin formulas on expanders (Urquhart 1987).

  So no scheme that certifies UNSAT by RUP lemmas over the original variables can be polynomial on every CNF.
* **What extending the union to every CNF needs, at the least, is a stronger certificate system:** extension variables (as in DRAT / extended resolution), or algebraic certificates such as AA9's GF(2) transcripts for parity. Plus a polynomial bound on that system's certificates for every unsatisfiable CNF, which is the open NP vs coNP question.
* **Within this repository's verifiers, the first concrete gap is the adder chain above:** its decision is polynomial, but its RUP certificate is exponential in input bytes. Interval lemmas in X117's lexicographic form are the candidate route to a polynomial certificate there.

## Files

* Code: `experiments/claude_aa16_fixed_scheme.py`
* Results: `experiments/results/aa16-fixed-scheme/run.json`
