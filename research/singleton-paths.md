# One singleton among paths of demand partners

The three open one-slack paths now have satisfying assignments checked
against the original clauses. The largest uses 48,812 logical storage
words and 1,497,444 operations, including verification. The previous
frontier search exceeded its 200,000-word storage limit on each of them.
[Build ledger](../experiments/results/cnf-singleton-paths/build.json) ·
[Earlier slack controls](forced-partners.md).

## Which demand can sit alone?

Suppose a signed rectangle has $2w-1$ demand rows and $w$ resource
columns. Choose one true cell in each row of a satisfying assignment.
Join two demands in a graph if some column permits them to share. When
this graph is a union of paths, three demands cannot share a column.
Counting the selected cells forces exactly one column to hold a singleton
and every other column to hold two demands.

Each even path must be paired from one endpoint to the other. Each odd
path needs a singleton, so three or more odd paths prove UNSAT immediately.
On a unique odd path, numbering positions from zero, the singleton must
have an even position. Removing it leaves two even subpaths whose
pairings are forced. For any one of these choices, a matching of the
resulting pairs to distinct permitted columns leaves exactly one free
column for the singleton. The solver constructs the signed assignment and
checks the entire input. All eligible choices can be enumerated in
polynomial time for this rectangle family.

Moving the singleton forward by two vertices replaces one pair. The matcher
keeps assignments for all surviving pairs, including assignments made before
an earlier augmentation failed. It can move any previously assigned pair
to free a resource. A failed augmentation identifies a set of pairs that
collectively have too few resources. That same set refutes every later
singleton position up to and including the last position before a member
of the set changes. The solver jumps to the first uncovered position.
[Implementation](../experiments/cnf_singleton_paths.py).

## What the verifier checks

An UNSAT certificate contains the signed matrix, a partition of the demands
into ordered paths, and an ordered sequence of Hall subsets. The verifier
checks the row clauses and recovers the binary exclusions from raw CNF.
Every actual sharing edge must lie between consecutive demands of a
submitted path. The paths may overestimate possible partners. The verifier
uses the actual permissions to count the resource union of each Hall subset.

In the parity case, the verifier checks the path partition and counts odd
paths. In the unique-odd-path case, it starts at the first singleton
position, reconstructs the forced pairs, checks their claimed shortage
and calculates how far the witness extends. It rejects omitted positions
and unused trailing witnesses. Cold replay uses neither layout discovery
nor matching search.

## Coverage and cost

Each case has a combined discovery and verification budget of two million
logical operations and 200,000 storage words. Total work includes stopped
attempts. Cold work counts verification of retained answers in a separate
process. The five inherited slack paths are part of the 603 inherited inputs.

| Inputs | Previous → current decisions | Previous → current work | Cold work | Peak words, build / cold |
| --- | ---: | ---: | ---: | ---: |
| Inherited panel | 581 → 584 of 603 | 225,683,170 → 224,507,421 | 47,544,111 | 199,998 / 141,985 |
| Inherited one-slack paths | 2 → 5 of 5 | 4,084,606 → 2,908,857 | 739,115 | 48,812 / 12,848 |
| New competing pairs and three odd paths | 4 → 10 of 10 | 8,735,229 → 5,513,499 | 1,823,906 | 32,733 / 31,579 |
| New repairs, interior singletons and joined paths | 6 → 15 of 15 | 12,464,013 → 9,941,876 | 2,528,805 | 52,198 / 13,752 |
| New odd cycles | 2 → 2 of 5 | 4,076,415 → 4,094,015 | 58,598 | 199,998 / 3,552 |
| New permitted triples | 2 → 2 of 5 | 4,316,642 → 4,329,426 | 58,598 | 199,992 / 3,552 |

Over the 30 inherited and new path comparisons, carrying forward assignments
reduced augmentations from 641 to 485 at the same 37 attempted singleton
positions. Total work went from 18,371,286 to 18,364,232. In a separate
comparison, retaining the assignments but visiting every eligible position
took 83 attempts and 18,382,739 operations. The two forms of reuse save
matching work. Layout recovery and checking still account for much of the
end-to-end cost. The five inherited SAT cases each succeeded on their first
choice, so both savings arise in the fresh controls.

In the largest conflict case, two Hall witnesses cover all nine singleton
positions. Adding one permission gives a checked model. In another control
the singleton must lie in the interior, and joining two of three odd paths
changes a parity refutation into a satisfiable instance. The checkpoint
retains 336 SAT models and 277 UNSAT proofs across 638 inputs. It reuses 579
parent payloads and stores 34 payloads in 680,879 bytes.

Two runs reproduced the generated source bytes, proof bytes and logical
ledgers. An independent enumerator tries each singleton and perfect pairing
and checks its resource assignment from scratch. It confirmed the ten
new-format refutations and all 30 fresh triangle-free labels. For each of
the five triple controls a separate construction satisfies the raw clauses.
Tests compare all 4,096 signed edits of a seven-demand path with exhaustive
row assignments, change the certificate and source independently, and cover
a matching update that displaces a previously assigned later pair.
[Protocol](../experiments/results/cnf-singleton-paths/protocol.json) ·
[Cold replay](../experiments/results/cnf-singleton-paths/replay.json) ·
[Tests](../solver/test_cnf_singleton_paths.py).

## The odd-cycle boundary

Closing the odd path with an endpoint edge on the spare resource restores
satisfiability in all five conflict controls. The three larger odd cycles
reach the fallback's storage limit. With one odd cycle and disjoint even
paths, every cycle vertex is a possible singleton. Removing it leaves a
single even path with a forced pairing. Moving the singleton two steps
around the cycle exchanges one pair, and this order visits every vertex
of an odd cycle. This gives a next test for matching reuse. A refutation
must cover that full traversal, including where the cyclic order wraps.

The checkpoint leaves 19 inherited inputs and six fresh boundary controls
open. Three of the fresh controls permit triple occupancy. In those
instances the argument forcing exactly one singleton no longer applies.
