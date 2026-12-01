# One chord in an odd cycle of demand partners

The six previously open one-chord encodings now have checked answers. Three
are satisfiable only when the pairing uses the chord. The other three retain
a resource shortage after the chord is added.
[Inherited cycle experiment](singleton-cycle.md) ·
[Build ledger](../experiments/results/cnf-singleton-chord/build.json).

## Two choices for one shared pair

The input has a signed rectangle of demand clauses, one row per demand and
one column per resource. Two rows can use the same column only if their
selected literals avoid a binary exclusion. On this family the solver
recovers even paths and an odd cycle with one chord from the union of those
permissions. The chord joins the only two degree-three vertices. Removing
it must recover the path and cycle partition. Each column must separately
exclude triple occupancy. Three pair permissions on different columns can
form a triangle in the union and still pass that check.

With $2w-1$ rows and $w$ columns, selecting one true cell in each row
forces one singleton and $w-1$ pairs. The even paths pair from their
endpoints, since the odd component needs the singleton. The remaining
possibilities are disjoint.

* If the chord is omitted, deleting a singleton on the cycle forces all
  other pairs. Moving the singleton two vertices rotates the pairing.
* If the chord is used, its endpoints must occupy one column together.
  Removing them leaves two paths of opposite parity. Only every other
  vertex of the odd path can be the singleton, starting at an endpoint.
  All other partners in the component are then forced.

Both branches draw their resources from the same columns. The solver keeps
the column assignment for each surviving row pair, including pairs that
move to another position in the matching. If a set of pairs has fewer
available columns than pairs, its Hall witness rules out every later
pairing containing that set, in either branch. There is also a shared
bound for all pairings. A cycle of length $2m+1$ needs $m$ columns for
pairs. The union of the columns supporting any cycle edge **or the chord**,
together with the columns available to any chosen subset of fixed path
pairs, must have room for all $m$ pairs and that subset.

The current partial matching can also rule out a pool certificate. Let $U$
be the internal column union, $f$ the number of fixed path pairs and $t$
the number of those pairs already matched to distinct columns outside $U$.
Any subset $S$ of fixed pairs retains at least $|S|-(f-t)$ such columns.
If $|U|+t$ is at least $m+f$, then $U$ together with the resources of
$S$ has room for $m+|S|$ pairs for every $S$. The solver can skip the
separate matching used to search for that particular certificate.

A successful matching supplies a model checked against the signed input.
For a refutation, the cold verifier binds the submitted graph to the
original clauses once and checks for a permitted triple involving the
chord. For each Hall witness it counts the union of the actual column
permissions. It independently checks coverage by removing each possible
singleton and, when selected, the chord endpoints. Every surviving run of
consecutive cycle vertices must have even length and pair from its end.
A shared pool proof needs only the column union and the fixed pair subset.
[Solver and verifier](../experiments/cnf_singleton_chord.py) ·
[Tests](../solver/test_cnf_singleton_chord.py).

## Measurement

Each input has a combined discovery and verification budget of two million
logical operations and 200,000 storage words. Counts below include stopped
attempts. The inherited chord row is a subset of the inherited panel.

| Cases | Previous → current decisions | Previous → current work | Cold verification work |
| --- | ---: | ---: | ---: |
| Inherited panel | 640 → 646 of 668 | 268,207,079 → 266,056,228 | 58,117,545 |
| Inherited one-chord cycles | 4 → 10 of 10 | 8,319,115 → 6,168,264 | 1,776,469 |
| Fresh one-chord cycles without a permitted triple | 6 → 18 of 18 | 17,353,739 → 12,532,564 | 3,445,964 |
| Fresh two-chord controls | 2 → 2 of 6 | 4,891,628 → 4,892,738 | 31,796 |
| Fresh per-column triangle controls | 1 → 1 of 3 | 2,441,724 → 2,441,724 | 12,014 |

The 28 one-chord comparisons expose where reuse saves work. With the pool
test disabled, retaining assignments reduced augmentations from 2,909 to
821 for the same 163 attempted matchings. Allowing old Hall witnesses to
skip candidates reduced attempted matchings from 398 to 163 with retained
assignments. Of the 235 skipped candidates, 32 used a witness found in the
opposite branch. In the largest inherited UNSAT case, three witnesses found
without the chord ruled out all seven candidates that used it.

On the largest shared-pool shortage, 19 fixed pairs and eight internal
pairs compete for 26 columns. One pool certificate replaced 18 Hall
witnesses and reduced total work from 1,435,273 to 1,403,853. Giving the
chord one more column restored SAT. Across all 28 comparisons, attempting
the pool test with a freshly built outside matching cost 18,787,101
operations. Checking already occupied columns first reduced this to
18,700,828, below the 18,747,326 operations with the pool test disabled.
Total work includes recognition, proof construction and checking.

Across the full 695-input panel, the prior rule decides 649 and the new
rule decides 667, comprising 368 SAT models and 299 UNSAT proofs. All
640 prior decisions on the inherited panel are preserved. The checkpoint
references 636 parent payloads and stores 31 payloads in 659,372 bytes.
Two runs reproduced the compressed inputs, proof bytes and logical build
and replay records. Cold replay verified all 667 answers with discovery
disabled. Independent matching enumeration and explicit signed assignments
checked all 27 fresh labels, including the six open cases. The new tests
also compare 2,187 seven-row domain edits to exhaustive row assignments,
enumerate pairings for every chord on cycles of sizes 5, 7, 9 and 11,
and exercise the occupancy bound, stale proofs and row indices above 63.

## Remaining boundary

On the new controls at the two larger sizes, the fallback exhausts its
storage budget on both two-chord variants and on a column that actually
permits three demands. The former retain the one-singleton counting rule.
The latter need a separate occupancy argument. The next experiment can
branch on a pair incident to a vertex with several partners, reuse the
one-chord rule on the residual graph, and check which Hall witnesses remain
valid across branches. A repair requiring both chords would distinguish
joint reasoning from trying each chord in isolation.
[Generated controls](../experiments/measure_cnf_singleton_chord.py) ·
[Protocol](../experiments/results/cnf-singleton-chord/protocol.json) ·
[Cold replay](../experiments/results/cnf-singleton-chord/replay.json).
