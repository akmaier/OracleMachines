"""Audit exact ternary cover projections and meter raw and projected solver routes."""
from itertools import combinations, permutations, product
from pathlib import Path
import sys

from . import cnf_palette_cover as cover
from . import measure_cnf_palette_correspondence as prior

base = prior.prior
SCHEMES = ('peel-transport', 'cover-scan', 'cover-cubes', 'cover-rank')


def repeated_core(six, size):
    """Put repeated noncritical neighbors before the six-vertex obstruction."""
    extra = size-6
    conflicts = {(u,c,v+extra,d) for u,c,v,d in six}
    conflicts.update((u,c,copy,d) for u,c,v,d in six if v == 4 for copy in range(3,3+extra))
    return conflicts, (0,0,3+extra,0)


def blockers(k, n, relations):
    by_vertex = [[set() for _ in range(3)] for _ in range(n-k)]
    for u,c,v,d in relations:
        by_vertex[v-k][d].add((u,c))
    return by_vertex


def raw_case(size, full, omit, seed, *, k=3, schemes=SCHEMES, expected=None):
    n = k+size
    relations, names = prior.rename(n, full, seed)
    raw, matrix = base.colors.from_conflicts(n,3,sorted(relations),seed+293)
    if expected is None:
        expected = 'unsat' if omit is None else 'sat'
    if omit is not None:
        u,c,v,d = omit
        key = (u,names[u][c],v,names[v][d])
        target = {-matrix[2*u][1+3*u+key[1]], -matrix[2*v][1+3*v+key[3]]}
        positions = [i for i,clause in enumerate(raw) if set(clause) == target]
        if len(positions) != 1:
            raise ValueError('expected one raw clause for repair')
        raw.pop(positions[0])
        relations.remove(key)
    base.check_recovery(raw,matrix,n,relations)
    exterior = blockers(k,n,relations)
    extensions = 0
    for assignment in product(range(3),repeat=k):
        fixed = set(enumerate(assignment))
        options = [next((d for d,blocked in enumerate(colors) if fixed.isdisjoint(blocked)),None)
                   for colors in exterior]
        if None not in options:
            extensions += 1
            witness = list(assignment)+options
            groups = [(1+3*v+c,(2*v,2*v+1)) for v,c in enumerate(witness)]
            base.colors.previous.binary.previous.generator_model(raw,matrix,groups+[(0,(2*n,2*n+1))])
    if bool(extensions) != (expected == 'sat'):
        raise ValueError('independent source check disagrees')
    out = dict(seed=seed, vertices=n, clauses=len(raw), extendible_assignments=extensions,
               source=base.colors.previous.stars.old.rectangles.digest(raw), expected=expected)
    for label,limits in [('nominal',base.NOMINAL),('scaling',base.SCALING)]:
        out[label] = {}
        for scheme in schemes:
            row = prior.rule.solve(raw,limits,scheme=scheme)
            if row['verdict'] not in (expected,'open') or row['work'] != sum(row['stages'].values()):
                raise ValueError('raw verdict or accounting disagrees')
            if label == 'scaling' and row['verdict'] != expected:
                raise ValueError('raw scaling control unresolved')
            out[label][scheme] = row
    return out


def projection(n, conflicts, expected):
    results = {s:prior.run_projection(n,conflicts,base.SCALING,s) for s in SCHEMES}
    if any(row['verdict'] not in (expected,'open') for row in results.values()):
        raise ValueError('incorrect projected verdict')
    return results


def sharp_family(k, perfect):
    targets = ([(0,i,j) for i,j in combinations(range(1,k),2)] if perfect
               else list(combinations(range(k),3)))
    relations = set()
    for v,triple in enumerate(targets,k):
        for d,u in enumerate(triple):
            if perfect:
                relations.update((u,c,v,c) for c in range(3))
            else:
                relations.add((u,0,v,d))
    n = k+len(targets)
    choices, graph, denied = prior.projected(n,relations)
    info = {}
    kept = cover.representatives(tuple(range(k)),range(k,n),choices,graph,denied,
                                 prior.rule.packed.Meter(limits=base.SCALING),info,parity=True)
    colors = blockers(k,n,relations)
    for target,triple in enumerate(targets):
        if perfect:
            assignment = [0]*k
            assignment[triple[1]], assignment[triple[2]] = 1,2
        else:
            assignment = [int(u not in triple) for u in range(k)]
        fixed = set(enumerate(assignment))
        failures = [v for v,group in enumerate(colors) if all(fixed & options for options in group)]
        if failures != [target]:
            raise ValueError('distinguishing assignment failed')
    if kept != list(range(k,n)):
        raise ValueError('lost an indispensable constraint')
    return dict(info, witnesses=len(targets))


def rank_audit():
    ps = list(permutations(range(3)))
    full = {(u,c,v,p[c]) for v,(a,b) in enumerate(product(ps,repeat=2),3)
            for u,p in enumerate((tuple(range(3)),a,b)) for c in range(3)}
    choices,graph,denied = prior.projected(39,full)
    out = {}
    groups = blockers(3,39,full)
    for parity in (False,True):
        info = {}
        kept = cover.representatives((0,1,2),range(3,39),choices,graph,denied,
                                     prior.rule.packed.Meter(),info,parity=parity)
        for xs in product(range(3),repeat=3):
            fixed = set(enumerate(xs))
            def blocked(v):
                return all(fixed & opts for opts in groups[v-3])
            if any(map(blocked,kept)) != any(map(blocked,range(3,39))):
                raise ValueError('lost assignment in projection')
        out['rank' if parity else 'cubes'] = info
    return out


def measure():
    six,_ = prior.six_vertex_cover()
    raw, projected, strips = {}, {}, {}
    for size in (6,9,18):
        full,omit = repeated_core(six,size)
        for trial in range(2):
            for name,edit in [('full',None),('repair',omit)]:
                raw[f'{size}/{trial}/{name}'] = raw_case(size,full,edit,730410+trial+size)
    for size in (6,18,64,256,1024):
        n = size+3
        full,omit = repeated_core(six,size)
        for name,edit,expected in [('full',set(),'unsat'),('repair',{omit},'sat')]:
            c,_ = prior.rename(n,full-edit,738000+size)
            projected[f'{size}/{name}/cover-first'] = projection(n,c,expected)
            reverse = {(n-1-v,d,n-1-u,a) for u,a,v,d in c}
            projected[f'{size}/{name}/cover-last'] = projection(n,reverse,expected)
    for width in (4,8,16,32,64):
        edges = [(u,u+width) for u in range(width)]
        edges += [tuple(sorted((b+i,b+(i+1)%width))) for b in (0,width) for i in range(width)]
        full = prior.twisted(prior.rectangle_edges(edges),(0,1))
        # One of the six ordered bipartite color pairs always avoids the twist.
        model = [2*((i//width+i%width)%2) for i in range(2*width)]
        if any((model[u],model[v]) == (c,d) for u,c,v,d in full):
            raise ValueError('strip control construction failed')
        c,_ = prior.rename(2*width,full,736100+width)
        strips[width] = projection(2*width,c,'sat')
    sharp = {k:{name:sharp_family(k,flag) for name,flag in [('partial',False),('perfect',True)]}
             for k in (3,4,6,8,12,16)}
    return dict(raw=raw, projected_only=projected, projected_strips=strips, sharp_families=sharp,
                normalized_matchings=rank_audit(), nominal_limits=vars(base.NOMINAL),
                scaling_limits=vars(base.SCALING), maximum_query_cover=cover.QUERY_LIMIT)


if __name__ == '__main__':
    prior.io.write(Path(sys.argv[1]),measure())
