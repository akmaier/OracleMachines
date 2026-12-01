"""Measure discovering exclusion bridges and transporting conditional occupancy proofs."""
from collections import Counter
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_bridge_messages as rule
from experiments import measure_cnf_contact_neighborhoods as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-contact-neighborhoods')
FILES = ('experiments/cnf_bridge_messages.py','experiments/measure_cnf_bridge_messages.py',
         'solver/test_cnf_bridge_messages.py')
SEED = 2026120119


def geometry(kind,scale):
    n = 9+scale
    lengths = [n]*4
    contacts = 7
    favored = {2}
    chain = [(0,2,1,2),(1,2,2,2),(2,2,3,2)]
    if kind=='star':
        links = [(0,2,i,2) for i in (1,2,3)]
    elif kind=='ports':
        favored = {2,3}
        links = [(0,2,1,3),(1,2,2,3),(2,2,3,3)]
    elif kind=='forest':
        links = chain[:2]
    elif kind=='unequal':
        lengths = [n-1,n,n+1,n]
        contacts = 6
        links = chain
    elif kind=='many':
        lengths = [7]*(4+scale)
        contacts = 5
        links = [(i,2,i+1,2) for i in range(len(lengths)-1)]
    elif kind=='two-port-ring':
        links = [(0,2,1,2),(1,3,2,3),(2,2,3,2),(0,3,3,3)]
    elif kind=='ring':
        links = chain+[(0,2,3,2)]
    elif kind=='odd':
        lengths = [7+scale]*5
        contacts = 5
        links = [(i,2,i+1,2) for i in range(4)]+[(0,2,4,2)]
    elif kind=='triangle':
        lengths = [n]*3
        links = chain[:2]+[(0,2,2,2)]
    elif kind=='parallel':
        favored = {2,3}
        links = chain+[(1,3,2,3)]
    else:
        raise ValueError('Unknown bridge topology')
    return lengths,contacts,favored,links


def shape(kind,scale,variant):
    lengths,k,favored,links = geometry(kind,scale)
    size = sum(lengths)
    starts,edges = [],set()
    start = 0
    for n in lengths:
        starts.append(start)
        edges.update((start+i,start+i+1) for i in range(n-1))
        edges.add((start,start+n-1))
        edges.update((start+a,start+b) for a,b in combinations(range(k),2))
        edges.update((start+a,start+b) for a in range(k) if a not in favored for b in (k,k+1))
        start += n
    edges.update((starts[i]+a,starts[j]+b) for i,a,j,b in links)

    def capacity(edit):
        # Exhaust the boundary states and complete the noncontact path in each block.
        tables = []
        for i,n in enumerate(lengths):
            ports = {a for j,a,_,_ in links if j==i} | {b for _,_,j,b in links if j==i}
            port_mask = sum(1 << v for v in ports)
            table = {}
            masks = [0]+[1 << v for v in range(k)]
            if edit and not i:
                masks.append(3)
            for mask in masks:
                first = int(bool(mask & (1 << (k-1))))
                if any(mask & (1 << v) for v in range(k) if v not in favored):
                    first = 2
                path = max(0,n-k-first-(mask & 1))
                state = mask & port_mask
                table[state] = max(table.get(state,0),mask.bit_count()+(path+1)//2)
            tables.append(table)
        return max(sum(t[s] for t,s in zip(tables,states)) for states in product(*tables)
                   if all(not (states[i] & (1 << a) and states[j] & (1 << b)) for i,a,j,b in links))

    best = capacity(False)
    after = best
    if variant=='edit':
        edges.remove((0,1))
        after = capacity(True)
    height = size+6
    width = height-(best-1)-4-int(variant!='enough')
    holes = [(0,a,b) for a,b in combinations(range(size),2) if (a,b) not in edges]
    for j in (1,2):
        begin = size+3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(begin,begin+3),2))
    return width,height,holes,'sat' if width+after+3>=height else 'unsat'


def fresh_panel(seed):
    for kind in ('star','ports','forest','unequal','many','triangle','parallel','ring','odd','two-port-ring'):
        for scale in range(3):
            seed += 1
            for variant in ('enough','short','edit'):
                w,h,holes,expected = shape(kind,scale,variant)
                name = f'bridge-{kind}-{scale}-{variant}'
                yield 'bridge-'+kind,name,rectangles.generated(w,h,holes,seed),expected


def cases(spec):
    protocol, baseline, proofs = (io.bound(spec['parent_'+k]) for k in ('protocol','build','proofs'))
    for group,name,source,expected,_,ancestor in old.cases(protocol):
        before = baseline['cases'][name]
        if rectangles.digest(source) != before['source']:
            raise ValueError('Inherited source changed')
        stored = before.get('stored')
        payload = proofs[name] if stored == 'new' else ancestor
        yield group,name,source,expected,before,payload if stored else None
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Generated source changed')
    with gzip.open(panel['path'],'rt') as stream:
        for group,name,source,expected in json.load(stream):
            yield group,name,source,expected,None,None


def trial(source, expected, *, reuse=True, condition=True, two_edge=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source,meter,reuse=reuse,condition=condition,two_edge=two_edge)
        row.update(mode=mode, discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source,proof,meter)
            if verdict != expected:
                raise ValueError('Verdict differs from expected')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick,
               bridges=meter.counts['found_exclusion_bridge'], queries=meter.counts['bridge_local_query'],
               templates=meter.counts['built_bridge_template'], hits=meter.counts['reused_bridge_template'],
               binding=meter.counts['binding_bridge_message'], conditioned=meter.counts['conditioned_bridge_column'],
               two_edge=meter.counts['found_two_edge_port'])
    return row,proof


def price_supplied_port(source,matrix):
    # The generator supplies only one row of one column. Find every block in each branch.
    meter = packed.Meter()
    graph = rule.crossing.source_columns(source,matrix,meter)[0]
    live = sum(1 << v for v,adj in enumerate(graph) if adj.bit_count()!=len(graph)-1)
    pivot = 2
    rest = live ^ (1 << pivot)
    cache,templates = {},[]
    off = rule.conditional_tree(graph,rest,cache,templates,meter,True)
    on = rule.conditional_tree(graph,rest & ~graph[pivot],cache,templates,meter,True)
    if off is None or on is None:
        raise ValueError('The supplied port left an unsupported conditional block')
    return dict(pivot=pivot,templates=templates,branches=[off[1],on[1]],
                bounds=[off[0].bit_count(),1+on[0].bit_count()],
                queries=meter.counts['bridge_local_query'],hits=meter.counts['reused_bridge_template'])


def build(dest,spec):
    start = perf_counter()
    rows, proofs = {}, {}
    fresh_count = 0
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if name in ('private-even-15-enough','private-even-15-short'):
            meter = packed.Meter(limits=replace(packed.Limits(),work=4_000_000))
            mode,extended = rule.propose(source,meter)
            discovery = meter.work
            verdict = rule.check(source,extended,meter)
            if verdict != expected:
                raise ValueError(f'Extended-budget disagreement on {name}')
            row['extended_budget'] = dict(limit=meter.limits.work,clauses=len(source),mode=mode,verdict=verdict,
                                          discovery=discovery,check=meter.work-discovery,work=meter.work,
                                          peak=meter.peak,counts=dict(meter.counts))
        if row.get('mode') in ('bridge-message-model','bridge-message-deficit'):
            separate,_ = trial(source,expected,reuse=False)
            row['uncached'] = {k:separate[k] for k in ('verdict','work','peak','queries','templates')}
            if row['conditioned']:
                tree,_ = trial(source,expected,condition=False)
                row['bridges_only'] = {k:tree[k] for k in ('verdict','work','peak','queries')}
            if row['two_edge']:
                without,_ = trial(source,expected,two_edge=False)
                row['without_two_edge'] = {k:without[k] for k in ('verdict','work','peak','queries')}
        if before is None:
            if group=='bridge-two-port-ring':
                width = max(map(len,source))
                height = sum(len(raw)==width for raw in source)
                matrix = old.old.control_matrix(height,width,spec['seed']+1+fresh_count//3)
                row['supplied_port'] = price_supplied_port(source,matrix)
            fresh_count += 1
            before,_ = old.trial(source,expected)
        if name in rows or (before['verdict'] != 'open' and before['verdict'] != row['verdict']):
            raise ValueError(f'Duplicate or lost case {name}: {row}')
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k:before[k] for k in ('verdict','work','peak')})
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['stored'] = 'parent' if inherited == payload else 'new'
            if row['stored'] == 'new':
                proofs[name] = payload
        rows[name] = row
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
             new_count=len(proofs), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest,spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    counts, checked, capacities, ports = {}, {}, {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group,Counter())[row['verdict']] += 1
        if before is None:
            width = max(map(len,source))
            height = sum(len(raw)==width for raw in source)
            seed = spec['seed']+1+len(capacities)//3
            matrix = old.old.control_matrix(height,width,seed)
            capacity = old.old.reference_capacity(matrix,source)
            capacities[name] = capacity
            if (capacity >= height) != (expected == 'sat'):
                raise ValueError(f'Independent capacity disagrees on {name}')
            if 'supplied_port' in row:
                port = row['supplied_port']
                meter = packed.Meter()
                graph = rule.crossing.source_columns(source,matrix,meter)[0]
                live = sum(1 << v for v,adj in enumerate(graph) if adj.bit_count()!=height-1)
                pivot = port['pivot']
                rest = live ^ (1 << pivot)
                seen = {}
                bounds = [rule.forest_bound(graph,mask,plan,port['templates'],seen,meter)+state
                          for state,(mask,plan) in enumerate(zip((rest,rest & ~graph[pivot]),port['branches']))]
                if (bounds!=port['bounds'] or len(seen)!=len(port['templates']) or
                        width+max(bounds)+3!=capacity):
                    raise ValueError('Supplied port disagrees with source replay')
                ports[name] = dict(source=row['source'],matrix_seed=seed,bounds=bounds,demands=height,
                                   capacity=capacity,templates=len(seen),queries=port['queries'],work=meter.work)
            if name.endswith('-short'):
                short = {tuple(sorted(c)) for c in source}
            elif name.endswith('-edit'):
                repair = {tuple(sorted(c)) for c in source}
                if len(short-repair) != 1 or repair-short:
                    raise ValueError('Edit must delete one exclusion')
        if row['verdict'] == 'open':
            if 'stored' in row:
                raise ValueError('Evidence saved for open case')
            continue
        tick = perf_counter()
        payload = proofs.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Certificate source changed')
        proof, meter = payload['evidence'], packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        if rule.check(source,proof,meter) != expected or row['verdict'] != expected:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter,tick)
    if proofs:
        raise ValueError('Unused saved evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_capacities=capacities, supplied_ports=ports,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), generated_sources=io.binding(panel),
                sources={f:io.sha(f) for f in FILES}, seed=SEED, limits=vars(packed.Limits()),
                design='Retain 1,137 signed inputs. Test 90 new branching, multi-port, disconnected, unequal, '
                       'repeated and cyclic arrangements. Compare full discovery with and without local transfer.')
    for key in ('manifest','protocol','build','proofs'):
        spec['parent_'+key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             bridge_messages={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv)==2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f)==digest for f,digest in spec['sources'].items())
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(rule.base,'layout',side_effect=AssertionError('cold layout')), \
                 patch.object(rule,'bridge_blocks',side_effect=AssertionError('cold bridge discovery')), \
                 patch.object(rule,'local_proof',side_effect=AssertionError('cold local construction')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
