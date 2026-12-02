# Recovering columns from a sample of signed exclusions

On the frozen 1,585-input panel, sampled coordinate discovery brings **15 of the 17 budget stops** inside the original limits. All nine previously open pair-domain and private-column cases verify, as do six of the eight 64-row shared-boundary cases. The nearest previous miss, a satisfiable formula with incomparable pair domains, falls from **2,011,540 to 1,733,584 logical operations** and from **198,055 to 60,460 peak words**. The baseline allows two million operations and 200,000 words for discovery and verification together. [Preceding gap](pair-deficits.md) · [Per-source measurements](../experiments/results/cnf-sampled-permissions/build.json).

## What the sample establishes

The discovery pass looks for long, disjoint signed demand clauses and uses their width and the source length to propose the dimensions of a dense rectangle. For shuffled inputs, it probes short runs of clauses in a deterministic permuted order. It joins two cells when a sampled binary exclusion suggests a common column. A component containing two cells from the same demand invalidates that proposal. Once there are as many majority components as columns and every demand has at most one missing membership, the missing positions follow from the proposed rectangle. For inputs grouped by column with the demands at the end, a few consecutive exclusion stars can supply a column's full set of rows directly. Both methods return just the signed matrix. [Discovery and checker](../experiments/cnf_sampled_permissions.py).

In a fresh process the checker reads every raw clause. It verifies the demand signs and variable identities, clears observed exclusions from one triangular permission table per column, and retains exclusions between columns. If the proposed columns were inferred incorrectly, the checker must still account for the actual formula. When distinct permitted row pairs are disjoint, matching pairs to columns gives the necessary sharing or a cover bounding it. When exceptional columns have disjoint row supports, each supported private exclusion graph can supply its own exact maximum independent set. Overlapping row supports use the existing shared-row packer, and cross-column exclusions use the linked solver. Every SAT placement from the new checker is also evaluated against the raw clauses during replay. [Cold replay and independent capacities](../experiments/results/cnf-sampled-permissions/replay.json).

On the archived incomparable-domain SAT input, discovery inspected 7,787 sampled clauses after looking for demand rows. Its work fell from 1,477,894 to 291,618 operations. Cold checking rose from 533,646 to 1,441,966 operations because the new certificate asks the verifier to reconstruct the permissions and the matching. The end-to-end saving is 277,956 operations, including the more expensive verification.

## Holding the signed formula fixed

The 36 new controls include twelve larger pair/private cases and 24 shared-row cases at 62, 64 and 66 rows. Each shared-row comparison uses the same signed clause set in two orders. Each repair removes one exclusion. Independent reference routines receive the control matrix and compute capacity from raw clauses by matching or enumeration. The measured solver receives only the raw formula.

| Fresh signed formula | Shuffled total work | Grouped total work | Answer |
| --- | ---: | ---: | --- |
| 64 rows, crossed pairings | 2,031,604 | 1,738,130 | UNSAT |
| 66 rows, repaired three-block packing | 2,298,402 | 1,989,568 | SAT |

Totals above two million come from the relaxed diagnostic run. In the first comparison, cold checking costs 1,635,515 operations in either order. The grouped probe recovers the coordinates in 102,615 operations, compared with 396,089 in shuffled order. The grouped probe skips the membership forest and uses 65,768 peak words. The shuffled probe uses 80,880.

## Coverage and remaining work

The new route verifies **21 of 36 fresh controls**, compared with six for the preceding portfolio on those same inputs. Combined coverage is **1,604 of 1,621**, with 897 SAT and 707 UNSAT decisions. The two remaining inherited stops are the shuffled 64-row crossed contradiction and its repair. Fifteen larger or newly relabeled controls also exceed the work cap. All 17 return the expected answer at double the limits, with peak storage below 100,000 words. These numbers describe the constructed panel.

The nearest fresh stop is the satisfiable 78-row nested-domain case, **1,529 operations** over budget. Its cold verifier uses 1,681,920 operations. Test whether a row can be bound directly by checked membership of its signed literals, eliminating repeated demand sorting while still detecting duplicates, missing rows, and stray clauses. The separate structural question remains whether fixing two mismatched edges in the same connected choice component can recover a reusable matching.

Reproduce in a new directory with `python3 -m experiments.measure_cnf_sampled_permissions /tmp/sampled-permissions-run`. The protocol binds the parent artifacts and source fingerprints. The build, proofs, protocol and cold replay can be compared byte for byte across runs. [Protocol](../experiments/results/cnf-sampled-permissions/protocol.json) · [Checkpoint](../experiments/results/cnf-sampled-permissions/checkpoint.json) · [Regression tests](../solver/test_cnf_sampled_permissions.py).
