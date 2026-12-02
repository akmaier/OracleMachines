"""Reproduce the raw-input coloring frontier experiment. The solver receives only clauses."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import sys

from . import cnf_palette_frontier as rule
from . import measure_cnf_palette_coloring as colors

io = colors.previous.io
NOMINAL = rule.packed.Limits(work=2_000_000, storage=200_000)
SCALING = rule.packed.Limits(work=24_000_000, storage=500_000)
METHODS = {'layers': ('layers', True), 'input': ('input', True), 'unmerged': ('layers', False)}


def grid(width, length):
    return [(v, v+1) for v in range(width*length) if (v+1) % length] + [
        (v, v+length) for v in range((width-1)*length)]


def comb(k):
    return [(i, k+i) for i in range(k)] + [(i, i+1) for i in range(k-1)]


def forbidden(edges):
    return {(u, c, v, c) for u, v in edges for c in range(3)}


def check_recovery(raw, planted, n, expected):
    """Align the returned signed literals with generator coordinates outside query time."""
    meter = rule.packed.Meter(limits=SCALING)
    matrix = rule.coordinates(raw, meter)
    by_row = {frozenset(row): i for i, row in enumerate(planted)}
    row_ids = [by_row[frozenset(row)] for row in matrix]
    column_ids = [planted[row_ids[0]].index(lit) for lit in matrix[0]]
    if any(row[j] != planted[row_ids[r]][col] for r,row in enumerate(matrix)
           for j,col in enumerate(column_ids)):
        raise ValueError('coordinates differ from planted permutation')
    lower, links = rule.linked.relations(raw, matrix, meter)
    rows, choices, _, denied, _ = rule.project(lower, links, meter)
    if {tuple(sorted(row_ids[r] for r in pair)) for pair in rows} != {(2*v,2*v+1) for v in range(n)}:
        raise ValueError('recovered pairs differ')
    for pair, cols in zip(rows, choices):
        v = row_ids[pair[0]]//2
        if {column_ids[j] for j in cols} != {1+3*v+c for c in range(3)}:
            raise ValueError('recovered choices differ')
    actual = {(*divmod(column_ids[j]-1, 3), *divmod(column_ids[k]-1, 3))
              for j,k in denied if column_ids[j] < column_ids[k]}
    if actual != expected:
        raise ValueError('projected conflicts differ')


def probe(raw, expected, limits, method):
    policy, merge = METHODS[method]
    row = rule.solve(raw, limits, order_policy=policy, merge=merge)
    if row['verdict'] not in (expected, 'open') or row['work'] != sum(row['stages'].values()):
        raise ValueError('wrong verdict or stage accounting')
    return row


def structure_case(n, edges, seed, *, edit=(), expected='sat'):
    raw, matrix = colors.instance(n, 3, edges, seed)
    conflicts = forbidden(edges)
    for u,c,v,d in edit:
        clause = [-matrix[2*u][1+3*u+c], -matrix[2*v][1+3*v+d]]
        raw.insert(len(raw)//2, clause)
        conflicts.add((u,c,v,d))
    check_recovery(raw, matrix, n, conflicts)
    nominal = probe(raw, expected, NOMINAL, 'layers')
    paired = {method:probe(raw, expected, SCALING, method) for method in METHODS}
    if paired['layers']['verdict'] != expected:
        raise ValueError('scaling route failed a target')
    return dict(vertices=n, edges=len(edges), extra_clauses=len(edit), seed=seed, clauses=len(raw),
                source=colors.previous.stars.old.rectangles.digest(raw), expected=expected,
                nominal=nominal, scaling=paired)


def measure():
    scaling = {}
    for trial in range(2):
        def add(name, n, edges, **kwargs):
            scaling[f'{name}/{trial}'] = structure_case(n, edges, 770_000+100*trial+n, **kwargs)

        for k in (2, 4, 6, 8, 12):
            add(f'comb-{k}', 2*k, comb(k))
            row = scaling[f'comb-{k}/{trial}']['scaling']['layers']
            if (row['max_boundary'], row['peak_states']) != (1, 3):
                raise ValueError('comb bound violated')
        for w,length in ((1,8),(2,4),(2,8),(2,12),(3,4),(3,6),(3,8),(4,6)):
            add(f'strip-{w}x{length}', w*length, grid(w,length))
            if scaling[f'strip-{w}x{length}/{trial}']['scaling']['layers']['max_boundary'] > 2*w:
                raise ValueError('diagonal layer bound violated')
        for n in (6,12):
            # In K4 minus 01, vertices 0 and 1 must take the same color. Leaving
            # one color permitted is SAT. Its final binary exclusion gives UNSAT.
            edges = [e for e in combinations(range(4),2) if e != (0,1)] + [(i,i+1) for i in range(3,n-1)]
            for count in (2,3):
                add(f'critical-{n}-{count}', n, edges, edit=[(0,c,1,c) for c in range(count)],
                    expected='sat' if count == 2 else 'unsat')

    four, totals = {}, Counter()
    edges = list(combinations(range(4),2))
    for mask in range(1<<len(edges)):
        graph = [e for i,e in enumerate(edges) if mask & (1<<i)]
        expected = 'sat' if any(all(p[u]!=p[v] for u,v in graph)
                                for p in product(range(3), repeat=4)) else 'unsat'
        raw, matrix = colors.instance(4, 3, graph, 465000+mask)
        check_recovery(raw, matrix, 4, forbidden(graph))
        row = probe(raw, expected, NOMINAL, 'layers')
        if row['verdict'] != expected:
            raise ValueError('four-vertex graph left open')
        four[str(mask)] = {k:row[k] for k in ('verdict','peak_states','work')}
        totals[expected] += 1
    # More general palettes can have a satisfiable assignment outside the projection.
    # An exclusion touching a spare row is an explicit unsupported boundary.
    raw, matrix = colors.instance(4, 3, [], 90221)
    raw.append([-matrix[0][1], -matrix[-1][-1]])
    outside = rule.solve(raw, NOMINAL)
    if outside.get('stop') != 'link-outside-private-pairs' or outside['verdict'] != 'open':
        raise ValueError('unaccounted singleton link')
    return dict(nominal_limits=vars(NOMINAL), scaling_limits=vars(SCALING), scaling=scaling,
                four_vertices=four, four_counts=dict(totals), unsupported=outside)


if __name__ == '__main__':
    io.write(Path(sys.argv[1]), measure())
