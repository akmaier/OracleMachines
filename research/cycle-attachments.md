# Finding and detaching odd cycles in private-column exclusions

The solver found the bridge directly in each of the three archived two-11-cycle
inputs. It returned two models and a refutation. All three previous attempts
exceeded the 200,000-word storage budget. The new costs include recovering the
signed rectangle, finding the attachment, constructing evidence and checking
it against the original CNF.

| Archived input | Verdict | Discovery work | Check work | Peak words |
| --- | --- | ---: | ---: | ---: |
| Exact threshold | SAT | 159,069 | 52,492 | 15,719 |
| One column short | UNSAT | 115,276 | 63,113 | 11,558 |
| One cycle edge removed | SAT | 148,039 | 48,857 | 14,758 |

The deficit proof bounds 28 demands by 27 places. The earlier watch obtained
the same bound using the generator's bridge location. The measured solver
receives only the clauses. [Source-only measurements](../experiments/results/cnf-cycle-attachments/build.json) ·
[Earlier audit](pequalnp-watch.md).

## Why a single attachment vertex suffices

Work within the sharing support of a private column. Suppose an induced
odd cycle of length $2k+1$ meets the rest of the exclusion graph through
edges incident to just one cycle vertex $u$. Its edges bound its occupancy
by $k$. Removing $u$ leaves an even-length path that can still seat $k$.
Consequently any placement on the remaining graph combines with a
maximum placement on the cycle that avoids $u$. This holds for any number
of external edges at $u$.

The recognizer walks through degree-two vertices from a vertex of degree
at least three. When a walk returns to its starting vertex in an odd number
of edges, it has found the cycle and the only vertex through which it can
touch the rest. The solver drops those external edges from its working
masks, sets the cycle aside and checks the remaining graph for another
attachment. Newly exposed cycles can then use the same rule.

The existing cycle and matching solver handles the relaxed masks. For
UNSAT its upper bound remains valid when the original exclusions are
restored. For SAT, if a detached cycle occupies its attachment vertex,
rotate its row assignments by one step. The predecessor was unoccupied on
this column because it is a cycle neighbor. Moving whole signed rows keeps
the other columns feasible. A row in the cycle has sharing permissions
only in this private column, so any other column occupied by a cycle row
was used singly. Detached cycles use disjoint rows, and every dropped
exclusion has an endpoint at a hub that is now unoccupied. Both evidence
types use the previous raw-clause checker.
[Discovery and model repair](../experiments/cnf_cycle_attachments.py) ·
[Cold verifier](../experiments/cnf_private_cycles.py).

## Matched controls and coverage

| Fresh signed controls | Previously checked | Now checked |
| --- | ---: | ---: |
| Three cycles joined in a chain | 3/9 | 9/9 |
| Two exclusions leaving the same vertex on one cycle | 6/9 | 9/9 |
| Two odd paths joined at forced endpoints | 9/9 | 9/9 |
| Two exclusions at distinct vertices on both cycles | 6/9 | 6/9 |

Each group uses lengths 5, 9 and 13, with an exact threshold, a deficit,
and a one-clause SAT repair at each length. All 36 labels were verified
by independently extracting exclusions and solving each private support
with the include/exclude recurrence. In the two-path control both
maximum placements require their respective bridge endpoint. Keeping
that edge in the bipartite matching calculation loses one place.
Deleting it invalidates the deficit proof and restores SAT.

On three 13-cycles, the solver found two attachments and checked the
45-demand threshold in 38,311 peak words. On all 822 inherited inputs
coverage rose from 804 to 807. Among the 804 previously decided inputs,
the new search added a median of 22 logical operations. It used less work
on six smaller bridge cases, saving 51,125 operations in aggregate across
all 804. Cold replay on all 858 inputs verified
474 models and 366 refutations. The checkpoint references 799 parent
payloads and stores 41 new payloads in 505,001 bytes. A second run reproduced
the control and proof bytes and all logical work and storage counts.
[Controls](../experiments/measure_cnf_cycle_attachments.py) ·
[Regression tests](../solver/test_cnf_cycle_attachments.py) ·
[Checkpoint](../experiments/results/cnf-cycle-attachments/checkpoint.json) ·
[Cold replay](../experiments/results/cnf-cycle-attachments/replay.json).

## Next test

Eighteen inputs remain open. Fifteen are inherited. The three fresh
storage stops join two 13-cycles at two distinct vertices on each side.
On an odd cycle, forbidding two distinct vertices leaves paths of total
odd length (including an empty path for adjacent vertices). One path
has odd length and the other even, so alternating along both still seats
$k$ vertices. This gives a candidate extension when the solver can
identify the cycle and verify that every external contact touches one of
the two specified vertices. Test the deficit and the one-edge repair,
where only one side remains a cycle. Include a control with three
attachment vertices. Forbidding three consecutive vertices on a pentagon
leaves room for only one occupant.
