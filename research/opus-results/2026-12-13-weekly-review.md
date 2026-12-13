# Weekly review · December 7–13, 2026

A reusable proof can survive a substantial change in presentation. On nine modulo-totalizer sizes, a blind structural rule refuted all 27 shuffled UNSAT presentations. The frozen v7 policy also produced 27 models for their SAT siblings. The newer policy's advantage on a different, locked holdout reproduced. Its original margin of 32 presentations became 27 on replay. The week established a recursive rule on a specified family and left an explicit complement for the measured portfolio.

## What changed during the week

| Review | Unit and finding | Remaining question |
|---|---|---|
| [Dec 7](2026-12-07-noon-review.md) | All 22 additional fresh decisions had a planted separator. | Can the separator be discovered from the original clauses? |
| [Dec 8](2026-12-08-noon-review.md) | F114 decided 1,372 of 1,480 distinct normalized sources. | 74 SAT and 34 UNSAT remained. The standalone separator-table checker also admitted a false proof. |
| [Dec 9](2026-12-09-noon-review.md) | General CDCL closed those 108 misses. A supplied-modulus structural arm separately refuted four graph controls beyond matched CDCL. | The expanded archive had 105 unresolved unique sources. Recognition cost and proof-rule soundness required further work. |
| [Dec 10](2026-12-10-noon-review.md) | The first recorded presentations gave 3,688 decisions for 4,008 source IDs. In W6, 109 later successes followed a previous timeout. | Could an executable policy spend just one clock per source? |
| [Dec 12](2026-12-12-noon-review.md) | On 3,500 W6 sources, a one-clock portfolio alone refuted 285 that matched CDCL missed. CDCL alone solved two SAT cases. Later v7 covered 3,454/3,500. | The v7 complement has 25 SAT and 21 UNSAT sources. [Names and hashes](../../experiments/results/cnf-opus-dec12-review/summary.json) |
| Dec 13 | The candidate certified 155/164 presentations in a paired cold rerun, including every mixed-counter presentation. Both arms received identical bytes, withheld truth and one ten-CPU-second deadline each. | Nine random sources exceeded the clock in both arms. The candidate's coverage on all 3,500 W6 inputs still needs a paired run. |

The rows use different families, policies and units. Their counts do not form a cumulative coverage percentage.

## Locked holdout and remaining original sources

The X127 protocol was committed at `dabc888de` before the results at `bd8a5fb32`. The rerun verified both manifest file lists, regenerated all 164 byte hashes, alternated arm order, and used the unchanged workers in three paired jobs. The mixed formulas use three new combinations of previously studied counter encodings. There are four presentations for each of 36 mixed bases, plus one each for 20 random bases. Base-level counts expose dependence among presentations. [Locked protocol](../../experiments/results/x127-third-holdout/protocol.json) · [Original run](2026-12-13-X127-third-holdout.md)

| Measured coverage | Opus v7 | Opus v7j | Review v7 | Review v7j |
|---|---:|---:|---:|---:|
| Presentations, out of 164 | 116 | 148 | 128 | 155 |
| Mixed SAT, out of 72 | 72 | 72 | 72 | 72 |
| Mixed UNSAT, out of 72 | 38 | 66 | 47 | 72 |
| Random, out of 20 | 6 | 10 | 9 | 11 |
| First presentation, out of 56 bases | 38 | 46 | 44 | 47 |
| Every presentation, out of 56 bases | 32 | 44 | 37 | 47 |

The candidate alone gained 32 in the original pair and 27 on replay. The comparator alone gained zero in either pair. The six renamed H2/H3 sources at k=3, n=32 that Opus left open all passed on replay at 5.26–6.09 CPU seconds. Both policies also refuted random source 15. A separate checker process accepted all 283 answers across the two X127 arms. These comprised 162 models, 119 capacity-Hall proofs and two RUP proofs. The candidate found ten random models and one random refutation. CPU caps and byte equality were verified; the cause of the timing differences is open. The reviewer used macOS arm64 with Python 3.14.5. AA2 calls for repeated measurements recording runtime, hash seed and stage costs. Use the candidate as the comparator for new holdouts; AA1 measures possible losses on W6 before promotion there.

The nine remaining X127 IDs are `R_n200_{3,4,5,7,8,11,12,13,14}_base`. All join by raw SHA-256 to X138's UNSAT entries, established by Opus with a longer, separately checked RUP run. They remain unresolved for both ten-second policies here. X138's four unclassified n=250 draws are on a different panel. On W6, Y4 reports that an independently budgeted standalone arm solved 11 of v7's 46 misses, nine SAT and two UNSAT. Of the other 35, structural arms declined 31 and ran out of search time on four. Those 11 remain in v7's single-clock complement. [X138](2026-12-13-X138-random-residual.md) · [Y4](2026-12-13-Y4-complement.md) · [Hashes and paired evidence](../../experiments/results/cnf-opus-dec13-review/)

## Correspondence and recursive reuse

For X4 we regenerated 54 signed and shuffled presentations, independently checked the domain and injectivity of each signed map, and compared the full multiset of mapped clauses to the new CNF. The blind worker received only the source path and output directory. Its 27 refutations passed a fresh checker; it declined all SAT siblings. The independently run frozen v7 returned 27 checked refutations and 27 clause-checked models. A valid witness can transport through any valid symmetry. These results neither identify a unique planted permutation nor measure an extra obstacle from permuting registers before a global random relabeling. AA3 isolates an exchange of exactly two IDs per row, with and without the final shuffle. [X4 construction](2026-12-13-X4-role-correspondence.md)

Y11 holds an s-bit boundary of a repeated gadget. Starting at zero, each layer adds either one or two modulo 2^s. By induction the endpoints after t layers are exactly the residues of the integers from t through 2t. The chain is SAT precisely when at least one reachable endpoint is allowed. An accepting path supplies a model; excluding all reachable endpoints supplies a refutation. We enumerated every choice-bit path and every forbidden endpoint set for s=1,2,3 and t=1,2,4, and checked 714 models and 114 RUP refutations against the generated clauses. Fixed s allows reuse of one finite transition table for arbitrary length.

Two costs matter. First, Y11's implementation takes s, t and the forbidden endpoints as arguments and builds the chain. A recognizer for arbitrary DIMACS bytes has additional work to do. Second, the generator writes exactly s + 2ts·2^s + |R| clauses. Its 4^s table queries are exponential in boundary width, yet at most quadratic in this explicit clause count. This count does not bound the cost of each solver invocation on an arbitrary gadget. AA5 compares an explicit table to a compact adder encoding at the same width. [Y11 rule](2026-12-13-Y11-recursive-rule.md) · [Independent checks](../../experiments/results/cnf-opus-dec13-review/families.json)

## What would settle the coverage question?

A finite collection of recognizable subclasses can overlap. Putting each accepted input in the first class that accepts it gives a disjoint partition once the residual class is included. Its mathematical content is the cost and coverage of those classes. One recursive branching rule can decide every finite CNF with exponential worst-case work. A finite union covering every CNF with sound, polynomial-time recognition and decision, including all routing and expansion costs, would yield a polynomial-time SAT algorithm. A fixed corpus or a proof-size lower bound for one system cannot establish that every efficient scheme fails. We corrected Z2's inference about all certificate kinds. Among the repository's routes are algebraic cancellation, counting and Hall checks as well as RUP. [Review correction](2026-12-13-Z2-random-refutations.md) · [Proof dispatcher](../../verifier/verify_certificate.py)

The next work gives priority to transfer on W6, the nine random refutations, and a raw-clause recognizer for recursive families. Fifteen of eighteen assignments can start independently. Opus can replenish the queue before the next daily review. [Assignments](../../todo.md) · [External research review](../pequalnp-watch.md)

## Reproduction

From the repository root, set `d=experiments/results/cnf-opus-dec13-review` and use an empty scratch directory for `w`. Run `PYTHONPATH=. python3 "$d/replay.py" x4 "$w"`, then the same command with `x127` and `audit`. Both panels check source hashes; the audit separately reopens every decided artifact on byte-identical input. To check the independent chain and biclique tests run `PYTHONPATH=. python3 "$d/check_families.py" "$w/families.json"`. Replays near a deadline may change which cases certify. The saved ledgers preserve this run. The archive new-refutations.tar.gz contains the six refutations for the formerly unresolved mixed transforms and the random-source certificate with its external RUP trace. Pair each with the regenerated DIMACS bytes under the same filename stem for standalone checking.
