"""Measure edited perfect matchings and check a composable perfect-matching inequality gadget."""
from itertools import combinations, product
from pathlib import Path
from random import Random
import sys

from . import measure_cnf_palette_cover as old

prior = old.prior
SCHEMES = ('cover-scan', 'cover-rank', 'cover-mixed')
COLORS = range(3)


def split_core(six, size):
    full,repair = old.repeated_core(six,size)
    # Cover vertex 3 mirrors vertex 1; each outside vertex now has degree four.
    full = {(u,c,v+1,d) for u,c,v,d in full}
    full.update([(3,c,v,d) for u,c,v,d in full if u == 1])
    u,c,v,d = repair
    return full, (u,c,v+1,d), (1,0,v+1,0)


def truth(k, n, constraints):
    groups = old.blockers(k,n,constraints)
    answers = []
    for assignment in product(COLORS,repeat=k):
        fixed = set(enumerate(assignment))
        answers.append(all(any(fixed.isdisjoint(group) for group in vertex) for vertex in groups))
    return answers


def dense_panel(k, size, seed, planted):
    rng = Random(seed)
    full, edits = set(), []
    for v in range(k,k+size):
        row = []
        for u in range(k):
            perm = rng.sample(range(3),3)
            if planted and perm[0] == 2:
                perm[0],perm[1] = perm[1],perm[0]
            full.update((u,c,v,d) for c,d in enumerate(perm))
            c = rng.randrange(3)
            row.append((u,c,v,perm[c]))
        edits.append(row)
    variants = {'clean': [], 'single': [edits[0][0]],
                'one-hub': [row[0] for row in edits],
                'rotating-hub': [row[i%k] for i,row in enumerate(edits)],
                'concentrated-vertices': [edit for row in edits for edit in row][:size]}
    outputs = {}
    for name,drop in variants.items():
        relations = full-set(drop)
        n = k+size
        expected = truth(k,n,relations)
        if planted and not expected[0]:
            raise AssertionError('lost planted assignment')
        choices,graph,denied = prior.projected(n,relations)
        results = {}
        for scheme in SCHEMES:
            meter = prior.rule.packed.Meter(limits=old.base.SCALING)
            info = {}
            model = old.cover.decide(tuple(range(k)), choices, graph, denied, meter, info, scheme,
                                     profile=True)
            if (model is not None) != any(expected):
                raise AssertionError('incorrect decision')
            cost = info['bind_work']+info['compile_work']+info['query_work']+info['lift_omitted_work']
            if cost != meter.work:
                raise AssertionError('incomplete cover accounting')
            if scheme != 'cover-scan':
                # Offline preservation audit, independent of the selected SAT witness.
                survivors = set(old.cover.representatives(
                    tuple(range(k)),range(k,n),choices,graph,denied,
                    prior.rule.packed.Meter(limits=old.base.SCALING),{},
                    parity=True,split=scheme=='cover-mixed'))
                retained = {edge for edge in relations if edge[2] in survivors}
                if truth(k,n,retained) != expected or len(survivors) != info['representatives']:
                    raise AssertionError('a projected cover assignment changed')
            if model is not None:
                for v,c in enumerate(model):
                    meter.visit('verify_model_vertex', 4+len(choices[v]))
                    if c not in choices[v]:
                        raise AssertionError('invalid color')
                for u,v in ((u,v) for u in range(k) for v in graph[u]):
                    meter.visit('verify_model_edge', 5)
                    if (model[u],model[v]) in denied:
                        raise AssertionError('invalid edge')
            results[scheme] = dict(info, total_work=meter.work, verify_work=meter.work-cost,
                                   peak_words=meter.peak, verdict='sat' if model is not None else 'unsat')
        outputs[name] = dict(deletions=len(drop), damaged_cover=len({u for u,c,v,d in drop}),
                             damaged_exterior=len({v for u,c,v,d in drop}), extendible=sum(expected),
                             schemes=results)
    return outputs


def sharp(k, h, limit=None):
    middle = h+(k-h)//2
    triples = [(a,b,c) for b,c,a in product(range(h,middle),range(middle,k),range(h))]
    if limit is not None:
        triples = triples[:limit]
    full = {(u,d,v,d) for v,triple in enumerate(triples,k) for u in triple for d in COLORS}
    deleted = {(a,1,v,1) for v,(a,b,c) in enumerate(triples,k)}
    constraints = full-deleted
    n = k+len(triples)
    choices,graph,denied = prior.projected(n,constraints)
    stats = {}
    kept = old.cover.representatives(tuple(range(k)),range(k,n),choices,graph,denied,
                                     prior.rule.packed.Meter(limits=old.base.SCALING),stats,
                                     parity=True,split=True)
    colors = old.blockers(k,n,constraints)
    for target,(a,b,c) in enumerate(triples):
        x = [int(u<h) for u in range(k)]
        x[a],x[b],x[c] = 0,1,2
        fixed = set(enumerate(x))
        failures = [v for v,groups in enumerate(colors) if all(fixed & group for group in groups)]
        if failures != [target]:
            raise AssertionError('distinguishing assignment failed')
    if kept != list(range(k,n)):
        raise AssertionError('indispensable exterior vertex was dropped')
    return dict(stats, deletions=len(deleted), damaged_cover=len({u for u,c,v,d in deleted}),
                verified_distinguishing_assignments=len(triples))


def inequality_gadget():
    """Vertices 0 and 1 are terminals, 2 is private and 3, 4, 5 form the exterior."""
    constraints = set()
    for j,s in enumerate((1,1,2)):
        for u,shift in enumerate((0,s,-s-j)):
            constraints.update((u,c,3+j,(c+shift)%3) for c in COLORS)
    return constraints


def composed_graph(n, edges, gadget):
    result = set()
    for e,(u,v) in enumerate(edges):
        first = n+4*e
        names = [u,v,*range(first,first+4)]
        result.update((names[i],a,names[j],b) for i,a,j,b in gadget)
    return result


def count_composition(n, edges, relations):
    """Audit the renamed graph by enumerating each supplied private block in its own coordinates."""
    tables = []
    for e,(u,v) in enumerate(edges):
        private = list(range(n+4*e,n+4*e+4))
        names = [u,v,*private]
        local = [(names.index(i),a,names.index(j),b) for i,a,j,b in relations if j in private]
        if len(local) != 27:
            raise AssertionError('incomplete private block')
        counts = [[0]*3 for _ in COLORS]
        for x in product(COLORS,repeat=6):
            if all((x[i],x[j]) != (a,b) for i,a,j,b in local):
                counts[x[0]][x[1]] += 1
        tables.append(counts)
    extendible = models = 0
    for x in product(COLORS,repeat=n):
        count = 1
        for (u,v),table in zip(edges,tables):
            count *= table[x[u]][x[v]]
        extendible += int(count != 0)
        models += count
    return extendible, models


def verify_gadgets():
    gadget = inequality_gadget()
    # Enumerate all 3^6 complete assignments directly against the 27 forbidden pairs.
    counts = [[0]*3 for _ in COLORS]
    for x in product(COLORS,repeat=6):
        if all((x[u],x[v]) != (c,d) for u,c,v,d in gadget):
            counts[x[0]][x[1]] += 1
    if any(bool(counts[a][b]) != (a!=b) for a,b in product(COLORS,repeat=2)):
        raise AssertionError('gadget fails to implement inequality')
    cases = {}
    for n in (3,4,5):
        edges = list(combinations(range(n),2))
        for name,selected in [('clique',edges),('minus-edge',edges[:-1]),('cycle',[(v,(v+1)%n) for v in range(n)])]:
            constraints = composed_graph(n,selected,gadget)
            vertices = n+4*len(selected)
            if len(constraints) != 27*len(selected):
                raise AssertionError('incorrect edge composition')
            count = sum(all(x[u]!=x[v] for u,v in selected) for x in product(COLORS,repeat=n))
            renamed,_ = prior.rename(vertices,constraints,807020+vertices)
            extendible,models = count_composition(n,selected,renamed)
            if extendible != count:
                raise AssertionError('renamed block counts disagree with source graph')
            row = prior.run_projection(vertices,renamed,old.base.SCALING,'cover-mixed')
            expected = 'sat' if count else 'unsat'
            if row['verdict'] not in (expected,'open'):
                raise AssertionError('composed solver disagreed')
            cases[f'{n}/{name}'] = dict(edges=len(selected), vertices=vertices,
                                        terminal_colorings=count, full_models=models,
                                        expected=expected, solver=row)
    return dict(complete_assignments=3**6, extensions_by_terminal_pair=counts, composed=cases)


def measure():
    six,_ = prior.six_vertex_cover()
    raw = {}
    for size in (6,18):
        full,repair,neutral = split_core(six,size)
        for trial in range(2):
            for name,edit,verdict in [('intact',None,'unsat'),('repair',repair,'sat'),('neutral',neutral,'unsat')]:
                raw[f'{size}/{trial}/{name}'] = old.raw_case(
                    size,full,edit,802100+size+trial,k=4,schemes=SCHEMES,expected=verdict)
    dense = {f'{size}/{label}':dense_panel(6,size,804100+size,planted)
             for size in (8,32,128) for label,planted in [('free',False),('planted',True)]}
    lower = {f'{k}/{h}':sharp(k,h) for k in (6,12,18,24) for h in (1,k//3)}
    lower['18/6/10-deletions'] = sharp(18,6,10)
    return dict(supplied_cover=dense, raw=raw, lower_bound=lower, gadget=verify_gadgets(),
                nominal_limits=vars(old.base.NOMINAL), scaling_limits=vars(old.base.SCALING))


if __name__ == '__main__':
    prior.io.write(Path(sys.argv[1]),measure())
