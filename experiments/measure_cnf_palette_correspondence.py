"""Measure label transport and reversible low-degree extension on hidden palettes."""
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random
import sys

from . import measure_cnf_palette_frontier as prior

rule, io = prior.rule, prior.io
SCHEMES = ('frontier', 'transport', 'peel-transport')
IDENTITY = (0, 1, 2)


def rectangle_edges(edges):
    return {(u,c,v,c) for u,v in edges for c in IDENTITY}


def twisted(conflicts, edge):
    u,v = edge
    return (conflicts - rectangle_edges([edge])) | {(u,c,v,(c+1)%3) for c in IDENTITY}


def independent_matchings(edges, seed):
    rng = Random(seed)
    return {(u,c,v,d) for u,v in edges for c,d in enumerate(rng.sample(IDENTITY,3))}


def rename(n, conflicts, seed):
    rng = Random(seed)
    names = [rng.sample(IDENTITY, 3) for _ in range(n)]
    return {(u,names[u][a],v,names[v][b]) for u,a,v,b in conflicts}, names


def projected(n, conflicts):
    choices = [tuple(range(3*v,3*v+3)) for v in range(n)]
    graph, denied = [set() for _ in choices], set()
    for u,a,v,b in conflicts:
        p,q = choices[u][a],choices[v][b]
        graph[u].add(v)
        graph[v].add(u)
        denied.update(((p,q),(q,p)))
    return choices, graph, denied


def run_projection(n, conflicts, limits, scheme):
    choices, graph, denied = projected(n, conflicts)
    meter = rule.packed.Meter(limits=limits)
    result = dict(verdict='open')
    stage = None
    def advance(name):
        nonlocal stage
        stage = name
    try:
        witness = rule.projected_model(choices, graph, denied, meter, result, advance,
                                       scheme=scheme, order_policy='layers', merge=True)
        result['construction_work'] = meter.work
        if witness is not None:
            advance('verify_projected_witness')
            meter.visit('check_projected_length')
            if len(witness) != n:
                raise ValueError('invalid projected witness')
            for u, neighbors in enumerate(graph):
                meter.visit('check_projected_choice', 4+len(choices[u])+2*len(neighbors))
                if witness[u] not in choices[u]:
                    raise ValueError('invalid projected choice')
                for v in neighbors:
                    if u < v:
                        meter.visit('check_projected_edge', 3)
                        if (witness[u],witness[v]) in denied:
                            raise ValueError('invalid projected edge')
            result['witness_check_work'] = meter.work-result['construction_work']
        result['verdict'] = 'unsat' if witness is None else 'sat'
    except rule.packed.LimitReached as stop:
        result.update(stop=stop.resource, stopped_in=stage)
    return dict(result, work=meter.work, peak_words=meter.peak)


def blocked_triples(p, q):
    # Normalize the matching from the first left vertex to the identity.
    return sum(1 << i for i,(a,b,c) in enumerate(product(IDENTITY, repeat=3))
               if len({a,p[b],q[c]}) == 3)


def six_vertex_cover():
    patterns = list(permutations(IDENTITY))
    masks = sorted({blocked_triples(p,q) for p,q in product(patterns, repeat=2)})
    five = Counter(27-(a|b|c|d|e).bit_count() for a,b,c,d,e in combinations(masks,5))
    if len(masks) != 36 or min(five) != 3 or sum(five.values()) != 376992:
        raise ValueError('five-neighbor cover calculation failed')
    conflicts = set()
    for i,(p,q) in enumerate(product(range(2), range(3)), 3):
        for u, shift in enumerate((0,p,q)):
            conflicts.update((u,c,i,(c+shift)%3) for c in IDENTITY)
    blockers = []
    for left in product(IDENTITY, repeat=3):
        a,b,c = left
        p = int(a == b)
        q = (-a-b-p-c) % 3
        v = 3+3*p+q
        if {d for u,x,w,d in conflicts if w == v and left[u] == x} != set(IDENTITY):
            raise ValueError('invalid six-neighbor obstruction certificate')
        blockers.append(v)
    return conflicts, dict(normalized_masks=len(masks), five_distinct_masks=sum(five.values()),
                           surviving_left_assignments=dict(sorted(five.items())),
                           blocking_neighbor_by_lexicographic_triple=blockers)


def reference(n, conflicts, side):
    # Row-major greedy extension covers grids from their top and left neighbors.
    # Enumerate small controls independently, including the negative examples.
    if side is None:
        return next((x for x in product(IDENTITY,repeat=n)
                     if all((x[u],x[v]) != (c,d) for u,c,v,d in conflicts)), None)
    if n != side*side:
        raise ValueError('grid dimensions disagree')
    values = []
    for v in range(n):
        banned = {b for u,a,w,b in conflicts if w == v and values[u] == a}
        values.append(next(c for c in IDENTITY if c not in banned))
    return values


def raw_case(n, full, seed, *, side=None, omit=None, expected):
    relations, names = rename(n, full, seed)
    raw, matrix = prior.colors.from_conflicts(n, 3, sorted(relations), seed+293)
    if omit is not None:
        u,a,v,b = omit
        key = (u,names[u][a],v,names[v][b])
        target = {-matrix[2*u][1+3*u+key[1]], -matrix[2*v][1+3*v+key[3]]}
        pos = next(i for i,clause in enumerate(raw) if len(clause) == 2 and set(clause) == target)
        raw.pop(pos)
        relations.remove(key)
    prior.check_recovery(raw, matrix, n, relations)
    witness = reference(n, relations, side)
    if (witness is None) != (expected == 'unsat'):
        raise ValueError('independent CSP reference disagrees')
    if witness is not None:
        groups = [(1+3*v+c,(2*v,2*v+1)) for v,c in enumerate(witness)]
        groups.append((0,(2*n,2*n+1)))
        prior.colors.previous.binary.previous.generator_model(raw,matrix,groups)
    result = dict(vertices=n, clauses=len(raw), seed=seed, expected=expected,
                  source=prior.colors.previous.stars.old.rectangles.digest(raw))
    for label, limits in [('nominal',prior.NOMINAL), ('scaling',prior.SCALING)]:
        result[label] = {}
        for scheme in SCHEMES:
            row = rule.solve(raw, limits, scheme=scheme)
            if row['verdict'] not in (expected,'open') or row['work'] != sum(row['stages'].values()):
                raise ValueError('raw verdict or stage accounting disagrees')
            if label == 'scaling' and row['verdict'] != expected:
                raise ValueError('unresolved raw scaling control')
            result[label][scheme] = row
    return result


def measure():
    six, threshold = six_vertex_cover()
    raw, scaling = {}, {}
    for trial in range(2):
        seed = 833100+trial
        for side in (2,3,4,5):
            n = side*side
            base = rectangle_edges(prior.grid(side,side))
            variants = [('aligned',base), ('twisted',twisted(base,(0,1))),
                        ('independent',independent_matchings(prior.grid(side,side),seed+n))]
            for name, peers in variants:
                row = raw_case(n, peers, seed+n, side=side, expected='sat')
                if row['scaling']['peel-transport']['core'] != 0:
                    raise ValueError('grid left a nonempty core')
                transport = row['scaling']['transport']['transport']
                if ((name == 'aligned' and transport != 'aligned')
                        or (name == 'twisted' and transport != 'inconsistent-cycle')):
                    raise ValueError('unexpected transport result around a grid cycle')
                raw[f'square-{side}/{name}/{trial}'] = row
        k33 = rectangle_edges(product(range(3),range(3,6)))
        triangle = rectangle_edges(combinations(range(3),2))
        tail = rectangle_edges([(0,9),(9,10)])
        controls = [
            ('partial-square',4,rectangle_edges(prior.grid(2,2)),(0,0,1,0),'sat'),
            ('odd-cycle',3,triangle,None,'sat'),
            ('clique',4,rectangle_edges(combinations(range(4),2)),None,'unsat'),
            ('aligned-core-tail',8,k33 | rectangle_edges([(0,6),(6,7)]),None,'sat'),
            ('twisted-core',6,twisted(k33,(0,3)),None,'sat'),
            ('partial-core',6,k33,(0,0,3,0),'sat'),
            ('five-neighbors',8,{e for e in six if e[2] != 8},None,'sat'),
            ('six-obstruction',9,six,None,'unsat'),
            ('six-repair',9,six,(0,0,3,0),'sat'),
            ('six-obstruction-tail',11,six|tail,None,'unsat'),
            ('six-repair-tail',11,six|tail,(0,0,3,0),'sat'),
        ]
        for name,n,peers,omit,expected in controls:
            raw[f'{name}/{trial}'] = raw_case(n,peers,seed+n,omit=omit,expected=expected)
    for side in (4,8,16,32,64):
        n = side*side
        base = rectangle_edges(prior.grid(side,side))
        for name, peers in [('aligned',base), ('twisted',twisted(base,(0,1))),
                            ('independent',independent_matchings(prior.grid(side,side),556000+n))]:
            relations, _ = rename(n,peers,556000+n)
            scaling[f'{name}/{side}'] = {scheme:run_projection(n,relations,prior.SCALING,scheme)
                                         for scheme in SCHEMES}
            if any(row['verdict']=='unsat' for row in scaling[f'{name}/{side}'].values()):
                raise ValueError('incorrect projected grid decision')
            if scaling[f'{name}/{side}']['peel-transport']['verdict'] != 'sat':
                raise ValueError('projected grid exceeded the scaling budget')
    return dict(nominal_limits=vars(prior.NOMINAL), scaling_limits=vars(prior.SCALING),
                raw=raw, projected_only=scaling, obstruction_threshold=threshold)


if __name__ == '__main__':
    io.write(Path(sys.argv[1]), measure())
