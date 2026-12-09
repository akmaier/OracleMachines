"""W28: negative control for W13's canonical order.

W13 breaks ties by individualizing the FIRST member (smallest variable id)
of the smallest tied colour class. Renumbering auxiliary variables gives an
isomorphic component, so a canonical order must yield the same key; with
non-trivial automorphisms among auxiliaries the choice of the individualized
vertex could matter. Constructions (hole components recorded from V74's
builder on weak PHP UNSAT, k = 2, n = 8):
  plain       each encoding's components as generated (Sinz, totalizer,
              bubble, commander, order, adder)
  doubled     each component with a second copy of its encoder: the local
              clauses again with every auxiliary replaced by a fresh one
              (two interchangeable sub-encoders; still an at-most-k)
For every component: 20 isomorphic copies (a random permutation of the
auxiliary ids, seed i, and a random clause order); the number of distinct
W13 keys among the 20 (1 = canonical) is reported, with V66's
first-occurrence key for comparison (expected: up to 20).
  wl_trap     a synthetic component whose auxiliaries form a hexagon plus two
              triangles (all degree 2: colour refinement cannot split them),
              so the individualized vertex's cycle depends on the numbering

Run from the repository root: python3 -m experiments.claude_w28_w13_symmetry
Written by Opus (Claude Opus 5.5) for todo.md task W28.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_w13_invariant_holes as W13

OUT = Path('experiments/results/w28-w13-symmetry')


def components(cnf):
    seen = []
    o = V74.V66.canon
    V74.V66.canon = lambda vs, local: (seen.append((list(vs), [tuple(c) for c in local])), o(vs, local))[1]
    saved = V74.capacity
    V74.capacity = lambda *a: None
    try:
        V74.find_pass(cnf, Counter())
    finally:
        V74.V66.canon, V74.capacity = o, saved
    return seen


def doubled(vs, local):
    top = max(abs(l) for c in local for l in c)
    aux = sorted({abs(l) for c in local for l in c} - set(vs))
    m = {a: top + i + 1 for i, a in enumerate(aux)}
    return local + [tuple((1 if l > 0 else -1) * m.get(abs(l), abs(l)) for l in c) for c in local]


def copies(vs, local, n=20):
    aux = sorted({abs(l) for c in local for l in c} - set(vs))
    out = []
    for i in range(n):
        rng = random.Random(i)
        perm = aux[:]
        rng.shuffle(perm)
        m = dict(zip(aux, perm))
        loc = [tuple((1 if l > 0 else -1) * m.get(abs(l), abs(l)) for l in c) for c in local]
        rng.shuffle(loc)
        out.append(loc)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    gens = [('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp),
            ('order', V72.wphp), ('adder', V72.wphp)]
    for e, gen in gens:
        comps = components([tuple(c) for c in gen(2, 8, False, e)])
        for kind in ('plain', 'doubled'):
            for ci, (vs, local) in enumerate(comps[:3]):
                loc = local if kind == 'plain' else doubled(vs, local)
                cps = copies(vs, loc)
                w13 = {V74.V66.canon(vs, W13.canonical_local(vs, c)) for c in cps}
                v66 = {V74.V66.canon(vs, c) for c in cps}
                row = dict(encoding=e, construction=kind, component=ci, hole_vars=len(vs), clauses=len(loc),
                           auxiliaries=len({abs(l) for c in loc for l in c} - set(vs)),
                           w13_keys=len(w13), v66_keys=len(v66))
                rows.append(row)
                print(json.dumps(row), flush=True)
    # a construction colour refinement cannot resolve: auxiliaries forming a hexagon plus two triangles
    # (all of degree 2), attached to a 2-variable hole by one clause per auxiliary
    vs = [1, 2]
    aux = list(range(3, 15))
    edges = [(aux[i], aux[(i + 1) % 6]) for i in range(6)] + [(aux[6], aux[7]), (aux[7], aux[8]), (aux[8], aux[6]),
                                                                (aux[9], aux[10]), (aux[10], aux[11]), (aux[11], aux[9])]
    local = [(-1, -2)] + [(a, b) for a, b in edges] + [(-1, a) for a in aux]
    cps = copies(vs, local)
    w13 = {V74.V66.canon(vs, W13.canonical_local(vs, c)) for c in cps}
    row = dict(encoding='wl_trap', construction='hexagon+2triangles', component=0, hole_vars=2, clauses=len(local),
               auxiliaries=12, w13_keys=len(w13), v66_keys=len({V74.V66.canon(vs, c) for c in cps}))
    rows.append(row)
    print(json.dumps(row), flush=True)
    s = dict(components=len(rows), w13_canonical=sum(r['w13_keys'] == 1 for r in rows),
             w13_split=[(r['encoding'], r['construction'], r['component'], r['w13_keys']) for r in rows if r['w13_keys'] > 1],
             v66_canonical=sum(r['v66_keys'] == 1 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
