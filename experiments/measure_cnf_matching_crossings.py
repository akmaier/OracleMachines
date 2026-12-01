"""Measure matched cross permissions, star placements and permitted squares."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_matching_crossings as rule
from experiments import measure_cnf_crossing_contacts as old
from experiments.measure_cnf_cycle_attachments import control_matrix, reference_capacity

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-crossing-contacts')
FILES = ('experiments/cnf_matching_crossings.py', 'experiments/measure_cnf_matching_crossings.py',
         'solver/test_cnf_matching_crossings.py')
SEED = 2026120116


def shape(kind, n, variant):
    """Matched pairs, shared endpoints and a repair that completes a permitted square."""
    size = 2*n
    forbidden = {(start+i,start+i+1) for start in (0,n) for i in range(n-1)}
    forbidden.update(((0,n-1),(n,2*n-1)))
    left,right,allowed,loss = {
        'matching': (4,4,[(0,0),(3,3)],1),
        'perfect': (6,6,[(i,i) for i in range(6)],2),
        'fan': (4,5,[(1,0),(1,1)],1),
        'square': (5,5,[(1,1),(1,3),(3,1)],1),
        'loop': (6,6,[(a,b) for a,b in product(range(6),repeat=2) if b in (a,(a+1)%6)],2),
        'crown': (6,6,[(a,b) for a,b in product(range(6),repeat=2) if a!=b],0),
    }[kind]
    forbidden.update(product(range(left),range(n,n+right)))
    forbidden.difference_update((a,n+b) for a,b in allowed)
    if variant=='repair':
        forbidden.remove({'matching':(1,n+1),'perfect':(0,1),'fan':(1,n+3),
                          'square':(3,n+3),'loop':(0,1),'crown':(0,1)}[kind])
    height = size+6
    best = 2*(n//2)-loss
    width = height-(best-1)-4-int(variant!='enough')
    holes = [(0,a,b) for a,b in combinations(range(size),2) if (a,b) not in forbidden]
    for j in (1,2):
        start = size+3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(start,start+3),2))
    return width,height,holes


def fresh_panel(seed):
    for kind in ('matching','perfect','fan','square','loop','crown'):
        for n in (9,13,17):
            seed += 1
            for variant in ('enough','short','repair'):
                w,h,holes = shape(kind,n,variant)
                name = f'mixed-{kind}-{n}-{variant}'
                yield 'mixed-'+kind,name,rectangles.generated(w,h,holes,seed),'unsat' if variant=='short' else 'sat'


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


def trial(source, expected):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source,meter)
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
               pivots=meter.counts['trial_contact_pivot'], candidates=meter.counts['proposed_contact_split'],
               crossings=meter.counts['accepted_matching_partition'], pairs=meter.counts['mixed_isolated_pair'],
               centers=meter.counts['mixed_star_center'], bicliques=meter.counts['mixed_biclique'],
               residuals=meter.counts['mixed_distinct_residual'])
    if isinstance(proof,dict) and proof.get('format')==rule.FORMAT:
        row.update(demands=len(proof['matrix']), sides=[[len(a),len(b)] for _,a,b in proof['crossings']])
    return row,proof


def build(dest,spec):
    start = perf_counter()
    rows, proofs = {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row,proof = trial(source,expected)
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
            if group in ('mixed-loop','mixed-crown') and name.endswith('-short'):
                # Measure the cost of checking supplied sides separately from finding them.
                n = (height-6)//2
                cross = [[0,list(range(6)),list(range(n,n+6))]]
                proof = dict(format=rule.FORMAT,matrix=matrix,crossings=cross)
                meter = packed.Meter()
                meter.reserve(rule.evidence_words(proof))
                bound = rule.check_bound(source,proof,meter)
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
                design='Retain 966 signed sources. Compare both portfolios on 54 fresh controls for matched '
                       'pairs, fans, squares and crossings without leaf contacts. Independently solve the signed controls and verify repairs.')
    for key in ('manifest','protocol','build','proofs'):
        spec['parent_'+key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             matching_crossings={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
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
                 patch.object(rule,'discover_matching',side_effect=AssertionError('cold matching-side discovery')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
