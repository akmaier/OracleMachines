# Odd exclusion cycles with two contact vertices

The source-only solver now decides all three open inputs with two 13-cycles
joined at two distinct vertices on each side. All three previous attempts
exceeded the 200,000-word storage budget. The new peak was 20,205 words
including both discovery and verification.

| Archived input | Answer | Discovery work | Check work | Peak words |
| --- | --- | ---: | ---: | ---: |
| Exact threshold | SAT | 233,460 | 77,545 | 20,205 |
| One column short | UNSAT | 171,172 | 93,936 | 14,832 |
| One cycle edge removed | SAT | 220,657 | 72,816 | 19,142 |

The shortage certificate bounds 32 demands by 31 places. Both SAT cases
required changing the placement on a recovered cycle to respect the two
original exclusions. The solver receives the signed clauses alone.
[Per-source comparison](../experiments/results/cnf-two-contact-cycles/build.json).

## Recovering the cycle and composing its optimum

Restrict the column's exclusion graph to its sharing support. Rows outside
this support already conflict with every other row on the column. Suppose
an induced cycle on $2k+1$ vertices in the restricted graph has edges to
the remainder only at vertices $u$ and $v$. The cycle permits at most
$k$ occupants. Omit both contacts. The two remaining paths have
$2k-1$ vertices in total, so one path has odd order and the other even.
An empty path is possible when the contacts are adjacent. Taking
alternate vertices on each path seats exactly $k$. This placement
can coexist with any placement on the rest of the graph.

The recognizer starts at a vertex of degree at least three. It follows
chains through vertices of degree two and records their endpoints and
length parities. Two distinct chains to the same branch vertex form an
odd cycle when their lengths have opposite parity. A direct edge between
the endpoints is used as a length-one chain so there is no unused chord.
Interior vertices have exactly their two cycle neighbors. Only the two
endpoints can therefore meet the remaining graph. A chain returning to
its starting vertex recovers the earlier one-contact case.

After cutting the external edges, the solver reuses its existing cycle
and matching bounds. An UNSAT certificate for the relaxed graph replays
on the original exclusions. For a model that occupies either contact, the solver moves occupants
outside the target placement into vacant target rows. It swaps complete
signed row assignments between rows leaving and entering the column. Each moved row can share only in this column, so the swap
preserves the other columns' single occupancies. Once all detached
cycles avoid their contacts, every removed exclusion holds. The existing
checker evaluates the final assignment against the original CNF.
[Recognizer and model construction](../experiments/cnf_two_contact_cycles.py) ·
[Previous attachment rule](cycle-attachments.md).

## Controls and cost

Each group contains exact thresholds, one-column shortages and one-clause
repairs at cycle lengths 7, 11 and 15. The preceding solver and the new
solver used the same work and storage limits on the same signed sources.

| Fresh signed controls | Previously checked | Now checked |
| --- | ---: | ---: |
| Two separated contacts per cycle | 3/9 | 9/9 |
| Every cross edge between two contacts on each side | 3/9 | 9/9 |
| Three cycles joined through pairs of contacts | 3/9 | 9/9 |
| Complete cross edges on three separated contacts | 3/9 | 3/9 |
| Complete cross edges on three consecutive contacts and single-edge repairs | 6/9 | 6/9 |

The independent reference reads the signed exclusions and computes maximum
occupancy by recursively including or excluding a vertex. It verified all
45 labels, including the nine cases still open under the portfolio limits.
Cold replay verified 500 models and 379 refutations across 903 inputs.
All 840 previous answers survived. Their median change in logical work was
zero. Across those 840 inputs the solver saved 472,356 logical operations
in total. Of the 879 current certificates, 824 reuse parent payloads and
55 occupy 865,130 new bytes. A second run reproduced the compressed
sources, proof bytes and logical ledgers. On a chain of
three 15-cycles, the new rule found two attachments and checked the
51-demand threshold in 48,688 peak words.
[Benchmark](../experiments/measure_cnf_two_contact_cycles.py) ·
[Tests](../solver/test_cnf_two_contact_cycles.py) ·
[Checkpoint](../experiments/results/cnf-two-contact-cycles/checkpoint.json) ·
[Cold replay](../experiments/results/cnf-two-contact-cycles/replay.json).

## Where three contacts change the result

Twenty-four cases remain open. Fifteen come from the earlier panel.
The nine new ones consist of six separated-contact cases at lengths 11
and 15 and three consecutive-contact cases at length 15. When all nine
cross exclusions between the two triples are present, at least one side
must omit its entire triple. The lengths of the paths remaining on that
side determine the cost.

For contacts numbered 0, 2 and 4, two single-vertex paths and one
even-length path still seat $k$ occupants. For contacts 0, 1 and 2, the
remaining even-length path seats only $k-1$. Thus two 15-cycles with
all nine cross exclusions seat 14 rows in the first arrangement and 13
in the second. Deleting one cross exclusion in the consecutive arrangement
permits both of its endpoints to be occupied together and restores the
fourteenth place. This edit is a direct test of whether a proof actually
depends on the missing clause.

The next experiment can recover the two contact triples from the source
and certify the alternatives. With all nine exclusions present, one side
must avoid all its contacts. With one exclusion removed, there is one
additional way to use contacts on both sides. Compute path capacities under
each alternative, combine their upper bounds for UNSAT, and construct a
model when an alternative reaches the threshold.
