# Branching on demand partners

Trying every partner of a remaining demand closes all 16 previously open
chord and coupled-cycle cases. Across those 24 inherited inputs, verified
answers rise from 8 to 24 and logical work falls from 19,997,605 to
13,272,921 operations. A new ten-cycle input shows where this search
repeats work. Each of its 1,024 refutation leaves expresses a shortage
involving the same ten demands and nine resources.
[Previous cycle reduction](alternating-cycle.md) ·
[Solver and verifier](../experiments/cnf_partner_search.py).

## Search and evidence

Consider a signed rectangle with twice as many demands as resources and
no permitted triple on any resource. Choosing one true literal per demand
forces every resource to take exactly two demands. After selecting pairs,
each remaining demand must take one of its remaining neighbors in the union
of the resource permissions. The solver picks a demand with the fewest
such neighbors. Zero neighbors closes the branch, one forces a partner,
and several produce alternative subproblems. This argument also applies
when a chord yields a third pairing or two cycles compete for a resource.

A bipartite matching assigns selected pairs to distinct resources. When
a pair is added, the search starts from that pair and follows its possible
resources to the pairs that occupy them. Reaching a free resource allows
the assignment to be rearranged along the path. The solver records each
changed resource and its previous owner. Restoring those entries in reverse
order recovers the parent's matching for the next partner choice.

If the search reaches no free resource, all resources supporting the
reached pairs have owners among those pairs. The newly added pair is
unmatched. The reached set therefore has fewer supporting resources than
pairs. This closes a branch even if some demands still lack partners.
A complete matching gives an assignment checked against the original CNF.

A refutation lists its nodes in depth-first order. Each internal node
names a live demand and lists its partners. Each child inherits the pair
selected on its incoming edge. The verifier recovers the signed demand
rows and permitted pairs from raw clauses, rules out triangles on every
resource, and checks that every actual partner appears. It rejects missing
children and unused trailing nodes. At a shortage leaf it calculates the
supporting resources of the submitted pairs directly. An empty partner
list is valid only for a demand with no live neighbor. The verifier needs
no augmenting-path search.

The source policy retains the disjoint-pair, forced-pair and simple-cycle
methods. For a more general saturated residual graph it uses the partner
tree when the sharing demands and resources form a single component.
Disconnected components continue to use their existing local solvers.

## Coverage and cost

Each source receives two million logical operations and 200,000 storage
words for discovery, construction and verification combined. Total work
includes stopped attempts. Cold work counts verification on retained
answers in a separate process. The chord and coupled-cycle rows are
subsets of the inherited panel.

| Panel | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited inputs | 497 → 513 of 535 | 193,394,014 → 186,669,330 | 35,274,601 | 199,998 / 141,985 |
| Inherited cycles with a chord | 4 → 12 of 12 | 9,489,520 → 5,774,894 | 1,659,168 | 47,782 / 28,639 |
| Inherited coupled cycles | 4 → 12 of 12 | 10,508,085 → 7,498,027 | 2,162,218 | 54,495 / 32,809 |
| New independent cycles | 14 → 14 of 14 | 6,107,698 → 6,107,698 | 1,752,487 | 48,827 / 30,646 |
| New rings sharing resources with neighbors | 14 → 14 of 14 | 6,340,426 → 5,782,492 | 1,676,860 | 37,413 / 23,723 |
| New cycles sharing a common resource pool | 4 → 7 of 8 | 6,465,638 → 5,220,003 | 990,409 | 52,336 / 23,593 |

On 45 completed comparisons, restoring changed owners reduced augmenting
searches from 20,645 to 2,681 relative to rebuilding the matching at each
split. The two settings produced identical evidence. Both explored 664
splits. The rollback version made 2,121 owner writes and restored 1,487
entries. Total logical work fell by 1.55%, from 22,625,937 to 22,275,431.
The ten-cycle pool shortage exceeded the combined budget in both settings
and is excluded from that comparison.

Factoring the 14 independent-cycle controls avoided 110 splits. The
existing local solvers used 6,107,698 operations in total. Running the
partner search jointly on those same cases took 5,713,561. Component
separation alone did not give the lowest cost on this panel.

Across all 571 inputs, 548 answers replayed, up from 529. Every earlier
decision was preserved. The checkpoint reuses 489 parent payloads and
stores 59 new ones in 1,356,142 bytes. Two runs reproduced the source
and proof bytes and the logical ledgers. Cold replay disables matching
search and layout discovery. An independent implementation enumerates
perfect demand pairings and tests their resource assignments for all
22 tree refutations and all 36 fresh control labels. For the control-label
check it has access to the generator's cell map.

Tests compare all 512 three-pair support graphs with enumeration and verify
that rollback restores both the matching and its storage accounting. They
also check 4,096 signed resource edits of a six-demand bipartite graph
against exhaustive row assignments. Other tests change the refutation
or repair the source to check that the verifier rejects stale evidence.
[Protocol](../experiments/results/cnf-partner-search/protocol.json) ·
[Build ledger and comparisons](../experiments/results/cnf-partner-search/build.json) ·
[Tests](../solver/test_cnf_partner_search.py).

## A shortage that survives every branch

In the pooled controls, either pairing of each four-cycle gives its fourth
demand a partner that must use the common pool. Those fourth demands can
never share with one another. With eight cycles and seven pool resources
the solver closes all 256 leaves. With ten cycles and nine resources it
constructs all 1,024 shortage leaves using 1,344,030 operations. Verification
exhausts the remaining budget. A separate diagnostic replay using a fresh
verification budget took 1,295,619 operations, or 2,639,649 combined. This
case remains open in the measured source-only panel.

In the frozen ten-cycle source, each of the 1,024 Hall subsets contains
one pair for each of the same ten fourth demands. Their union of possible
sharing resources has size nine. Adding one permission gives the last
demand access to a tenth resource and restores SAT. The replay ledger
records the selected row indices and resource union on each pooled control.
These indices come from the labelled construction. The next experiment
is to discover such a set from the unlabelled source and bind its shortage
in one certificate, including cases with overlapping resource sets.

The other 22 open inputs are nine fixed sources, four large disjoint-pair
work stops, two private-resource cases, the six-pentagon case, and three
cases each with slack or triple occupancy.
[Cold replay and pooled row sets](../experiments/results/cnf-partner-search/replay.json) ·
[Control construction](../experiments/measure_cnf_partner_search.py).
