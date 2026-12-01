"""Measure source-discovered Boolean side partitions and their occupancy proofs."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_contact_side_sat as rule
from experiments import measure_cnf_matching_crossings as old
from experiments.measure_cnf_cycle_attachments import control_matrix, reference_capacity

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-matching-crossings')
FILES = ('experiments/cnf_contact_side_sat.py', 'experiments/measure_cnf_contact_side_sat.py',
         'solver/test_cnf_contact_side_sat.py')
SEED = 2026120117


def shape(kind, n, variant):
    """Two-way permissions and three-way controls with or without permitted bridges."""
    paths = kind=='paths'
    length = n+int(paths)
    three_groups = kind in ('three','linked')
    copies = 3 if three_groups else 2
    contacts = 5 if three_groups else 8
    size = copies*length
    forbidden = {(start+i,start+i+1) for start in range(0,size,length) for i in range(length-1)}
    if not paths:
        forbidden.update((start,start+length-1) for start in range(0,size,length))
    for u,v in combinations(range(copies),2):
        for a,b in product(range(contacts),repeat=2):
            if kind=='crown':
                excluded = a==b
            elif three_groups:
                excluded = True
            else:
                partners = 2 if paths else 3
                excluded = (b-a)%contacts >= partners
            if excluded:
                forbidden.add((u*length+a,v*length+b))
    if kind=='linked':
        forbidden.difference_update(((0,n), (n+4,2*n), (4,2*n+4)))
    loss = {'window':3,'crown':0,'paths':4,'three':4,'linked':4}[kind]
    best = copies*(length//2)-loss
    if variant=='repair':
        forbidden.remove((0,1))
    height = size+6
    width = height-(best-1)-4-int(variant!='enough')
    holes = [(0,a,b) for a,b in combinations(range(size),2) if (a,b) not in forbidden]
    for j in (1,2):
        start = size+3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(start,start+3),2))
    return width,height,holes


def fresh_panel(seed):
    for kind in ('window','crown','paths','three','linked'):
        lengths = (7,9,13) if kind in ('three','linked') else (9,13,17)
        for n in lengths:
            seed += 1
            for variant in ('enough','short','repair'):
                w,h,holes = shape(kind,n,variant)
                name = f'side-sat-{kind}-{n}-{variant}'
                yield 'side-sat-'+kind,name,rectangles.generated(w,h,holes,seed),'unsat' if variant=='short' else 'sat'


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


def trial(source, expected, *, tighten=True, factor=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source,meter,tighten=tighten,factor=factor)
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
               variables=meter.counts['side_variables'], clause_pairs=meter.counts['side_clause_pairs'],
               encoding_work=sum(v for k,v in meter.counts.items() if k.startswith('encode_')),
               side_search_work=sum(v for k,v in meter.counts.items() if k.startswith('side_search_')),
               search_nodes=meter.counts['side_search_node'], forced=meter.counts['side_search_unit'],
               seven_clique=meter.counts['seven_contact_clique'], component_alternatives=meter.counts['contact_component_alternatives'],
               no_partition=meter.counts['infeasible_side_instance'], bicliques=meter.counts['side_packing_biclique'])
    if row.get('mode')=='side-sat-deficit' and proof:
        row.update(demands=len(proof['matrix']),sides=[[len(a),len(b)] for _,a,b in proof['crossings']])
    return row,proof


def build(dest,spec):
    start = perf_counter()
    rows, proofs = {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
        if row.get('mode') in ('side-sat-model','side-sat-deficit'):
            first,_ = trial(source,expected,tighten=False)
            row['first_partition'] = {k:first[k] for k in ('verdict','work','peak','bicliques')}
        if row.get('mode') in ('component-side-model','component-side-deficit'):
            raw,_ = trial(source,expected,factor=False)
            row['two_sides_only'] = {k:raw[k] for k in ('verdict','work','peak','no_partition','search_nodes','clause_pairs')}
        if before is None:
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
    counts, checked, capacities, supplied = {}, {}, {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group,Counter())[row['verdict']] += 1
        if before is None:
            width = max(map(len,source))
            height = sum(len(raw)==width for raw in source)
            seed = spec['seed']+1+len(capacities)//3
            matrix = control_matrix(height,width,seed)
            capacity = reference_capacity(matrix,source)
            capacities[name] = capacity
            if (capacity >= height) != (expected == 'sat'):
                raise ValueError(f'Independent capacity disagrees on {name}')
            if group in ('side-sat-window','side-sat-crown','side-sat-paths') and name.endswith('-short'):
                # Measure the cost of checking supplied sides separately from finding them.
                n = (height-6)//2
                cross = [[0,list(range(8)),list(range(n,n+8))]]
                proof = dict(format=rule.previous.FORMAT,matrix=matrix,crossings=cross)
                meter = packed.Meter()
                meter.reserve(rule.evidence_words(proof))
                bound = rule.previous.check_bound(source,proof,meter)
                if bound != capacity:
                    raise ValueError('Supplied crossing disagrees with independent optimum')
                supplied[name] = dict(source=rectangles.digest(source), matrix_seed=seed, crossings=cross,
                                      capacity=bound, demands=height, work=meter.work, peak=meter.peak)
            if name.endswith('-short'):
                short = {tuple(sorted(c)) for c in source}
            elif name.endswith('-repair'):
                repair = {tuple(sorted(c)) for c in source}
                if len(short-repair) != 1 or repair-short:
                    raise ValueError('Repair must delete one exclusion')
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
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_capacities=capacities,
                                      supplied_side_checks=supplied,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), generated_sources=io.binding(panel),
                sources={f:io.sha(f) for f in FILES}, seed=SEED, limits=vars(packed.Limits()),
                design='Retain 1,020 signed sources. Compare both portfolios on 45 wider cycle, path and '
                       'three-way contact cases with or without bridges. Check capacities, signed one-clause repairs and supplied sides independently.')
    for key in ('manifest','protocol','build','proofs'):
        spec['parent_'+key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             contact_side_sat={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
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
                 patch.object(rule,'component_pack',side_effect=AssertionError('cold contact components')), \
                 patch.object(rule,'solve_sides',side_effect=AssertionError('cold side SAT')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
