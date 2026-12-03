"""Find, compile and lift two-terminal blocks without planted coordinates."""
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path
from random import Random
import json
import sys

from . import cnf_palette_blocks as blocks
from . import measure_cnf_palette_damage as damage

prior, base = damage.prior, damage.old.base
SCHEMES = ('cover-mixed', *blocks.SCHEMES)
GADGET = damage.inequality_gadget()


def endpoint_relation(conflicts):
    result = set()
    for x in product(range(3),repeat=6):
        if all((x[u],x[v]) != (c,d) for u,c,v,d in conflicts):
            result.add(x[:2])
    return result


def signature_keys(conflicts):
    choices,_,denied = prior.projected(6,conflicts)
    keys = set()
    for x,y in ((0,1),(1,0)):
        for spokes in permutations((3,4,5)):
            # One edit still leaves a perfect framing tree. Only the pivot's
            # local name order survives transport; try every possible pivot.
            for pivot in (0,1,2):
                for frame in permutations(choices[pivot]):
                    domains = list(choices)
                    domains[pivot] = frame
                    _,_,key = blocks.local_description((x,y,2,*spokes), domains, denied,
                                                       prior.rule.packed.Meter(),True)
                    keys.add(key)
    return keys


def canonical(u,c,v,d):
    return (u,c,v,d) if u<v else (v,d,u,c)


def shuffle(n, conflicts, seed):
    colored,_ = prior.rename(n,conflicts,seed)
    names = Random(seed+13).sample(range(n),n)
    return {canonical(names[u],c,names[v],d) for u,c,v,d in colored}


def expand(n, constraints):
    """Replace each matched edge by a fresh copy; transport the second terminal's labels."""
    match = {}
    for u,c,v,d in constraints:
        match.setdefault((u,v),{})[c] = d
    out = set()
    for e,((u,v),perm) in enumerate(sorted(match.items())):
        if set(perm) != {0,1,2} or set(perm.values()) != {0,1,2}:
            raise ValueError('expansion needs perfect edge matchings')
        first = n+4*e
        names = [u,v,*range(first,first+4)]
        for i,c,j,d in GADGET:
            out.add((names[i],perm[c] if i==1 else c,names[j],d))
    return n+4*len(match),out


def original_edges(n, family):
    if family == 'clique':
        return list(combinations(range(n),2))
    if family == 'near-clique':
        return list(combinations(range(n),2))[:-1]
    return [tuple(sorted((v,(v+1)%n))) for v in range(n)]


def compare(n, conflicts, expected):
    runs = {s:prior.run_projection(n,conflicts,base.SCALING,s) for s in SCHEMES}
    for scheme,row in runs.items():
        if row['verdict'] not in (expected,'open'):
            raise AssertionError('projected verdict disagrees')
        if scheme in blocks.SCHEMES and row['verdict'] != expected:
            raise AssertionError('block route exceeded projected control budget')
        if scheme in blocks.SCHEMES:
            accounted = sum(l['discovery_work']+l['projection_work'] for l in row['block_layers'])
            accounted += row['final_block_scan_work']+row['residual_work']+row['block_lift_work']
            if accounted+row.get('witness_check_work',0) != row['work']:
                raise AssertionError('projected work not accounted for')
    return dict(vertices=n, expected=expected, runs=runs)


def audit_edit(levels, edit):
    """With planted blocks for the audit only, propagate one changed edge to the root."""
    trace = []
    for (n,previous),(_,full) in reversed(list(zip(levels,levels[1:]))):
        i,c,j,d = edit
        e = (j-n)//4
        u,v = sorted({(x,y) for x,_,y,_ in previous})[e]
        start = n+4*e
        names = [u,v,*range(start,start+4)]
        local = {(names.index(x),a,names.index(y),b) for x,a,y,b in full if start<=y<start+4}
        changed = local ^ {(names.index(i),c,names.index(j),d)}
        old, new = endpoint_relation(local), endpoint_relation(changed)
        if old != {(a,b) for a,b in product(range(3),repeat=2) if (u,a,v,b) not in previous}:
            raise AssertionError('clean block differs from planted edge')
        delta = old ^ new
        if len(delta)>1 or (edit in full and len(new-old)!=1):
            raise AssertionError('invalid single-edit propagation')
        if not delta:
            trace.append(None)
            break
        a,b = delta.pop()
        edit = (u,a,v,b)
        trace.append(edit)
    return trace


def graph_panel():
    results = {}
    for family,sizes in [('clique',(4,6,12,24)),('near-clique',(4,)),('cycle',(3,8,32,128,512))]:
        for n in sizes:
            edges = original_edges(n,family)
            expected = 'unsat' if family=='clique' else 'sat'
            total,conflicts = expand(n,prior.rectangle_edges(edges))
            for trial in range(2):
                numbered = shuffle(total,conflicts,809100+n+trial)
                results[f'{family}/{n}/{trial}'] = compare(total,numbered,expected)
    nested = {}
    for label,n,expected in [('cycle',4,'sat'),('clique',4,'unsat')]:
        size = n
        constraints = prior.rectangle_edges(original_edges(n,label))
        levels = [(size,constraints)]
        for depth in (1,2,3):
            size,constraints = expand(size,constraints)
            levels.append((size,constraints))
            numbered = shuffle(size,constraints,810300+depth)
            row = compare(size,numbered,expected)
            layers = row['runs']['block-reuse']['block_layers']
            if len(layers)!=depth or sum(l['tables_built'] for l in layers)>6:
                raise AssertionError('nested blocks did not reuse the six keys')
            nested[f'{label}/{depth}'] = row
            if label == 'clique':
                edit = min(constraints)
                trace = audit_edit(levels,edit)
                if len(trace)!=depth or trace[-1] is None:
                    raise AssertionError('a deletion failed to reach the original clique')
                repaired = shuffle(size,constraints-{edit},810300+depth)
                repair = compare(size,repaired,'sat')
                dirty = repair['runs']['block-reuse']['block_layers']
                if len(dirty)!=depth or sum(l['tables_built'] for l in dirty)>6+depth:
                    raise AssertionError('single edit changed unaffected blocks')
                nested[f'clique-repair/{depth}'] = dict(repair,deleted=edit,propagated=trace)
    return results,nested


def controls():
    # Replay the exact numbering and private labels from the preceding failed query.
    clique = damage.composed_graph(4,original_edges(4,'clique'),GADGET)
    numbered,_ = prior.rename(28,clique,807048)
    replay = compare(28,numbered,'unsat')
    archive = Path(__file__).parent/'results'/'cnf-palette-damage'/'verification.json'
    historical = json.loads(archive.read_text())['gadget']['composed']['4/clique']['solver']
    if replay['runs']['cover-mixed'] != historical:
        raise AssertionError('baseline replay differs')
    paired = damage.composed_graph(2,[(0,1),(0,1)],GADGET)
    shifted = {(u,(c+1)%3 if u==1 and v>=6 else c,v,d) for u,c,v,d in paired}
    direct = {(0,c,1,(c+2)%3) for c in range(3)}
    cases = [('ambiguous',6,GADGET), ('broken-boundary',8,GADGET|{(0,1,6,0),(3,2,7,1)}),
             ('same-terminals',10,shifted|direct),
             ('same-terminals-repair',10,shifted|(direct-{(0,0,1,2)}))]
    results = {}
    for label,n,conflicts in cases:
        expected = 'unsat' if prior.reference(n,conflicts,None) is None else 'sat'
        results[label] = compare(n,shuffle(n,conflicts,815000+n),expected)
    return replay,results


def raw_panel():
    panel = {}
    # Use one encoding per graph and seed. All one-pair variants share every other clause.
    neutral = next((u,c,v,d) for u,v in product(range(3),range(3,6))
                   for c,d in product(range(3),repeat=2) if (u,c,v,d) not in GADGET
                   and endpoint_relation(GADGET|{(u,c,v,d)})==endpoint_relation(GADGET))
    for label,n in [('cycle',3),('clique',4)]:
        edges = original_edges(n,label)
        total = n+4*len(edges)
        full = damage.composed_graph(n,edges,GADGET)
        first = [*edges[0],n,n+1,n+2,n+3]
        for trial in range(2):
            seed = 814300+n+trial
            colors,names = prior.rename(total,full,seed)
            raw,matrix = base.colors.from_conflicts(total,3,sorted(colors),seed+293)
            for variant,edit in [('clean',None),('delete',min(GADGET)),('add-neutral',neutral)]:
                relations, source = set(colors), list(raw)
                if edit is not None:
                    i,a,j,b = edit
                    u,v = first[i],first[j]
                    c,d = names[u][a],names[v][b]
                    new = (u,c,v,d)
                    clause = [-matrix[2*u][1+3*u+c],-matrix[2*v][1+3*v+d]]
                    if variant=='delete':
                        relations.remove(new)
                        positions = [t for t,row in enumerate(raw) if set(row)==set(clause)]
                        if len(positions) != 1:
                            raise AssertionError('repair must remove one source clause')
                        source.pop(positions[0])
                    else:
                        relations.add(new)
                        source.insert(len(source)//2,clause)
                expected = 'sat' if label=='cycle' or variant=='delete' else 'unsat'
                # Check the edited local predicate and all original shared endpoint assignments.
                first_edges = GADGET if edit is None else (
                    GADGET-{edit} if variant=='delete' else GADGET|{edit})
                allowed = endpoint_relation(first_edges)
                ref = any((x[edges[0][0]],x[edges[0][1]]) in allowed and
                          all(x[u]!=x[v] for u,v in edges[1:]) for x in product(range(3),repeat=n))
                if ref != (expected=='sat'):
                    raise AssertionError('source reference disagreed')
                base.check_recovery(source,matrix,total,relations)
                item = dict(expected=expected,source=base.colors.previous.stars.old.rectangles.digest(source),
                            vertices=total,clauses=len(source),seed=seed)
                for budget,limits in [('nominal',base.NOMINAL),('scaling',base.SCALING)]:
                    item[budget] = {}
                    for scheme in SCHEMES:
                        row = prior.rule.solve(source,limits,scheme=scheme)
                        if row['verdict'] not in (expected,'open') or row['work'] != sum(row['stages'].values()):
                            raise AssertionError('incorrect raw result or ledger')
                        if budget == 'scaling' and scheme in blocks.SCHEMES and row['verdict'] != expected:
                            raise AssertionError('raw block control exceeded scaling budget')
                        item[budget][scheme] = row
                panel[f'{label}/{trial}/{variant}'] = item
    return panel


def measure():
    original = endpoint_relation(GADGET)
    edit_counts = Counter()
    keys = {'clean':signature_keys(GADGET),'add':set(),'delete':set()}
    stale = []
    choices,_,denied = prior.projected(6,GADGET)
    meter = prior.rule.packed.Meter()
    _,_,key = blocks.local_description(tuple(range(6)),choices,denied,meter,False)
    table = blocks.compile_table(key,meter)
    for u,v in product(range(3),range(3,6)):
        for c,d in product(range(3),repeat=2):
            edge = (u,c,v,d)
            edited = GADGET ^ {edge}
            kind = 'delete' if edge in GADGET else 'add'
            distance = len(endpoint_relation(edited) ^ original)
            edit_counts[f'{kind}/{distance}'] += 1
            keys[kind].update(signature_keys(edited))
            if distance == 0:
                for a,b in sorted(original):
                    x = (a,b,*table[3*a+b])
                    if (x[u],x[v]) == (c,d):
                        stale.append(dict(added=edge,invalidated_witness=x))
                        break
    graphs,nested = graph_panel()
    replay,small = controls()
    return dict(distinct_signatures={k:len(v) for k,v in keys.items()},
                stale_witnesses_on_neutral_additions=stale, all_single_edits=dict(edit_counts), projected=graphs,
                nested=nested,previous_four_clique=replay,boundary_controls=small,
                raw=raw_panel(), nominal_limits=vars(base.NOMINAL),
                scaling_limits=vars(base.SCALING))


if __name__ == '__main__':
    prior.io.write(Path(sys.argv[1]),measure())
