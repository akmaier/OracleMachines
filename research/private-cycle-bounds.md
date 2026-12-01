# Odd cycles in private-column exclusion graphs

The six open mixed five-cycle inputs and the older six-pentagon input now
have checked answers. All 767 earlier decisions survived. On the same
789 sources, coverage rose to 774. Adding 33 controls gives 450 checked
SAT models, 354 checked UNSAT proofs and 18 open inputs.
[Per-source comparison](../experiments/results/cnf-private-cycles/build.json).

## From forbidden pairs to a signed certificate

In a private column, each edge of the exclusion graph forbids two
rows from occupying that column together. On a cycle of length
$2k+1$, sum the edge inequalities $x_i+x_{i+1}\le1$. Each vertex
occurs twice, so at most $k$ rows can occupy the column. Number the
vertices from $0$ to $2k$. Taking vertices $1,3,\ldots,2k-1$ attains the
bound. Optima add across disconnected components. Isolated vertices, single edges and bipartite components
use the previous packing and matching rules. When sharing supports are
disjoint across columns, the corresponding packings can be placed
simultaneously. Any remaining demands occupy unused columns singly.
The source-model checker verifies the resulting assignment.

For a deficit the solver saves the signed demand clauses and partitions
their literals into cliques and odd cycles of bags. Each bag is a
clique, and every literal in one bag conflicts with every literal in
either neighboring bag. A cycle of $2k+1$ bags thus permits at most $k$
true literals. Rows outside the sharing support conflict with every
row on that column. They can join an existing clique or the first bag
of a cycle without increasing capacity. The checker verifies the clique
edges, both cyclic neighbors and the closing edge from the raw clauses.
It also verifies that the demands have disjoint literal sets and that
the bags and ordinary cliques partition those literals. A total capacity
below the number of source demands certifies UNSAT. Extra source clauses
can only strengthen this refutation.
[Discovery and independent checker](../experiments/cnf_private_cycles.py).

The six-pentagon input illustrates why column recovery matters. The
ordinary columns each form a connected exclusion component spanning all
30 demands. After recovering those 17 columns, one literal in each
demand remains. Their exclusions form six disjoint five-cycles on the
last column. The six cycles seat at most 12 rows, giving total capacity
29 for 30 demands. Splitting each pentagon into two exclusive pairs and
a singleton would only give a total bound of 35. The cyclic certificate
took 260,420 logical operations including checking, with a peak of
14,786 storage words. On the largest mixed five-cycle deficit the bound
was 39 for 40 demands, using 20,439 words. Its previous run stopped at
the 200,000-word storage limit.
[Saved certificates](../experiments/results/cnf-private-cycles/proofs.json).

The checkpoint reuses 736 parent proof payloads and stores 68 new ones
in 745,043 bytes. Two runs produced byte-identical controls and proof
payloads and identical logical work and storage counts. Cold replay
verified all 804 answers with discovery and matching disabled.
[Checkpoint](../experiments/results/cnf-private-cycles/checkpoint.json).

## Controls and remaining gaps

| Signed controls | Earlier checked | Now checked |
| --- | ---: | ---: |
| Four cycles on one column | 6/9 | 9/9 |
| A cycle with pairs and isolated rows | 9/9 | 9/9 |
| Cycles on two private columns | 6/6 | 6/6 |
| Two odd cycles joined by one exclusion | 6/9 | 6/9 |

Each family includes an exact threshold, a one-column deficit and a
repair. The deficit and repair use the same signed variable names and
differ by one binary exclusion. An independent calculation enumerates
subsets inside the actual exclusion components to verify every fresh
label. Tests check the local bound and an attaining packing against
brute force on all 408 accepted graphs among the 1,024 labeled graphs
on five vertices. Removing a required cycle exclusion invalidates the
saved deficit on the repaired formula.
[Controls](../experiments/measure_cnf_private_cycles.py) ·
[Tests](../solver/test_cnf_private_cycles.py) ·
[Cold replay](../experiments/results/cnf-private-cycles/replay.json).

Fifteen inherited cases remain open under the fixed budget. These are
nine general CNFs, four 32-row Hall cases, and two controls with fifteen
even cycles. The three fresh stops join two 11-cycles with one exclusion.
Their reference optima are known, but the portfolio exceeds its storage
budget during discovery. For the next experiment, remove the bridge
temporarily to obtain separate upper bounds. Then construct two packings
that attain their bounds while respecting the bridge. Test whether the
SAT placement, one-column deficit and one-edge repair all admit short
source-checked certificates.
