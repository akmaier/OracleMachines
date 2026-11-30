# Checked matching on rectangles with missing exclusions

A procedure starting from the clauses now finds the model for the signed
12-demand, 11-resource edit and proves UNSAT for its 13-by-11 counterpart.
It decides all 18 paired controls and 19 of 24 new controls under the
existing limits of two million work units and 200,000 logical words per input.
The 171 fixed inputs retain the same 162 source-only decisions and the same
nine work stops. Historical procedures supply the other nine decisions.
[Earlier experiment](signed-proof-transfer.md) · [Source policy and checker](../experiments/cnf_rectangle_matching.py).

## What can be shared

After normalization, each demand must be a clause of width at least three.
The demands have equal width and partition the raw variable names. Binary
clauses forbid pairs of signed choices. Each connected component of those
exclusions must contain one choice from every demand. Its degrees must describe
a clique or a clique missing one edge. In the second case the two endpoints
have degree two below the component size, are nonadjacent, and all other
vertices have full degree. Two choices in different demands can then share
this resource. Recovery uses the clauses alone. A deleted edge in a two-vertex
component disconnects it and can make this recognition test decline.

Construct a graph on the demands with one edge for each pair that may share a
resource. Keep one supporting resource if the same pair occurs several times.
For any model, trimming to one true choice per demand preserves the exclusions.
The doubly occupied resources now determine disjoint demand pairs. Conversely,
each edge of a matching has its own supporting resource because a resource
permits at most one pair. Assign the matched demands there and place every
remaining demand on a distinct unused resource. Thus with `d` demands, `r`
resources and maximum matching size `m`, **SAT holds exactly when
`d ≤ r + m`**. Intact rectangles overlap the previous rule and keep its
diagonal assignment or capacity-core certificate. [Initial proof and independent truth tables](pequalnp-watch.md#30-november-2026--missing-exclusions-reduce-to-demand-matching).

The constructor stops matching as soon as it has enough pairs for a model.
For a deficit, it first tries the empty barrier. If necessary it computes
a maximum matching using odd-cycle contraction, finds the demands exposable
by another matching of the same size, and returns their external neighborhood
as a barrier. Removing a matched demand frees its partner. A single alternating
path search from that partner tests whether the original size is attainable
without the removed demand. This yields the Gallai–Edmonds barrier with at most
one additional search per matched demand. [Edmonds' algorithm](https://doi.org/10.4153/CJM-1965-045-4) · [Decomposition and matching bound, theorems 1–2](https://math.mit.edu/~goemans/18438F09/lec3.pdf).

## What the verifier needs

A SAT certificate is an ordinary complete assignment checked on every raw
clause. An UNSAT certificate carries its signed demand matrix and a set of
demand indices `U`. The checker requires each demand to occur in the normalized
source, requires distinct variables throughout, then looks up every exclusion
in each matrix column. It reconstructs the allowed-pair graph independently.
If deleting `U` leaves `o` odd connected components, at least
`max(0, o − |U|)` vertices must be unmatched. At most `|U|` of those components
can receive a matching edge from the deleted vertices. Halving the resulting
upper bound on covered vertices bounds the number of pairs. The checker accepts
UNSAT only when resources plus that upper bound still fall short of demand.

This proof can survive added constraints, including a unit on a fresh variable,
because the certified subformula already suffices. A regression test adds an
allowed pair to a previously deficient star by deleting one exclusion. Its old
barrier is rejected on the resulting satisfiable input. Replay needs neither a
matching algorithm nor a catalog of previous answers. On a recognition miss,
the dispatcher runs the previous depth-16 source search under the remaining
budget. The cost of deciding general CNFs remains in this residual procedure.

## Coverage and costs

| Panel | Previous decisions | New decisions | SAT / UNSAT / open | Previous / new work | Cold check work | Peak logical words, build / cold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed | 162/171 | 162/171 | 106 / 56 / 9 | 46,590,383 / 46,588,054 | 1,844,470 | 51,120 / 20,897 |
| Paired complete and single deletion | 14/18 | 18/18 | 9 / 9 / 0 | 8,381,228 / 489,489 | 184,571 | 35,592 / 30,993 |
| New signed edits | 4/24 | 19/24 | 10 / 9 / 5 | 42,135,363 / 11,041,834 | 311,864 | 81,074 / 33,974 |

The fresh panel has widths 6, 9 and 11. At each width it includes repeated
pairs, a star, disjoint pairs, a path, an odd cycle with a separate edge,
and a triangle with three leaves. Matching decided **18/18** in this family.
Two further inputs per width concentrate several missing pairs in one column.
The fallback decided one of those six. These are designed boundary cases.
[Panel definitions](../experiments/measure_cnf_rectangle_matching.py) · [Per-input decisions and baseline costs](../experiments/results/cnf-rectangle-matching/build.json).

On the edited 12-by-11 input, discovery and model checking cost 45,060 and
7,593 work units. On the edited 13-by-11 input, discovery and barrier checking
cost 52,476 and 46,795 units. Per-case solve times summed to 0.73 seconds on
the fresh panel versus 2.93 seconds for the rerun baseline. These are single
machine timings. The build process including baseline runs and I/O used 7.52 s
and 45,858,816 bytes peak RSS. A separate process verified all 199 decisions
in 0.11 s at 46,497,792 bytes peak RSS. Recognition, matching and source search
were disabled during that replay. The ledger counts logical storage for one
proof and its working state. Process RSS also covers loaded case files and
Python objects. [Cold checks](../experiments/results/cnf-rectangle-matching/replay.json).

The run references 158 identical fixed certificates already on disk. Its 41
additional certificates occupy 98,990 bytes together. The compressed panel
of raw generated clauses occupies 77,301 bytes separately. A repeat produced
identical certificates, compressed inputs, decisions and logical counters.
The tests enumerate all 1,331 allowed edit patterns on one signed 5-by-3
rectangle over 32,768 raw assignments each, and all simple graphs through
five demands. A separate development comparison against NetworkX 3.6.1
agreed on 5,850 matching and upper-bound queries on graphs of 2–40 vertices.
[Regression checks](../solver/test_cnf_rectangle_matching.py) · [Checkpoint](../experiments/results/cnf-rectangle-matching/checkpoint.json).

All 2,875 solver tests passed. The manuscript builds with the new matching
proposition and all 96 previous proof blocks. Hash checks covered 89,798
artifact entries in 291 research manifests and four publication manifests.

## Next gap

Start with the five fresh work stops. All have exactly one resource with
several missing exclusions. At a deficit of two, two disjoint permitted pairs
in a single resource allow at most one double use. Three mutually compatible
demands in a resource can instead achieve one triple use. Condition on the
set of demands assigned to that exceptional column, remove those demands and
the column, and apply the matching rule to the remainder. A positive branch
must lift to a raw model. An UNSAT conclusion must check every admissible
branch or prove why a smaller set of branches suffices. Charge for generating
these choices as well as verifying them. The number of possible subsets can
grow exponentially for a general exceptional column.
