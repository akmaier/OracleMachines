"""Measure two-contact cycle detection and its three-contact boundary."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_two_contact_cycles as rule
from experiments import measure_cnf_cycle_attachments as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-cycle-attachments')
FILES = ('experiments/cnf_two_contact_cycles.py', 'experiments/measure_cnf_two_contact_cycles.py',
         'solver/test_cnf_two_contact_cycles.py')
SEED = 2026120113


def shape(kind, n, variant):
    """Build private supports with separated, dense, chained or three-vertex contacts."""
    count = 3 if kind == 'chain' else 2
    size = count*n
    forbidden = set()
    for start in range(0,size,n):
        forbidden.update((r,r+1) for r in range(start,start+n-1))
        forbidden.add((start,start+n-1))
    if kind == 'spaced':
        forbidden.update(((0,n), (3,n+2)))
    elif kind == 'mesh':
        forbidden.update(product((0,2),(n,n+3)))
    elif kind == 'chain':
        forbidden.update(((0,n), (2,n+2), (n+1,2*n), (n+4,2*n+3)))
    elif kind in ('triple-free','triple-blocked'):
        contact = (0,2,4) if kind=='triple-free' else (0,1,2)
        forbidden.update(product(contact,[n+i for i in contact]))
    else:
        raise ValueError('Unknown contact shape')
    best = count*(n//2)-int(kind=='triple-blocked')
    if variant == 'repair':
        # In the blocked case, allowing just one cross pair lets both
        # rings attain their maxima. The other repairs open an odd cycle.
        forbidden.remove((0,n) if kind=='triple-blocked' else (0,1))
    height = size+6
    width = height-(best-1)-4-int(variant!='enough')
    holes = [(0,a,b) for a,b in combinations(range(size),2) if (a,b) not in forbidden]
    for j in (1,2):
        start = size+3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(start,start+3),2))
    return width,height,holes


def fresh_panel(seed):
    for kind in ('spaced','mesh','chain','triple-free','triple-blocked'):
        for n in (7,11,15):
            seed += 1
            for variant in ('enough','short','repair'):
                w,h,holes = shape(kind,n,variant)
                name = f'contacts-{kind}-{n}-{variant}'
                yield 'contacts-'+kind,name,rectangles.generated(w,h,holes,seed),'unsat' if variant=='short' else 'sat'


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
               single=meter.counts['single_contact_cycle'], double=meter.counts['two_contact_cycle'],
               cuts=meter.counts['relaxed_exclusion'], repacked=meter.counts['repacked_cycle'])
    if isinstance(proof,dict) and proof.get('format')==rule.base.FORMAT:
        row.update(demands=len(proof['demands']), capacity=len(proof['groups'])+
                   sum(len(ring)//2 for ring in proof['cycles']))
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
    counts, checked, capacities = {}, {}, {}
    for group,name,source,expected,before,inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group,Counter())[row['verdict']] += 1
        if before is None:
            width = max(map(len,source))
            height = sum(len(raw)==width for raw in source)
            matrix = old.control_matrix(height,width,spec['seed']+1+len(capacities)//3)
            capacity = old.reference_capacity(matrix,source)
            capacities[name] = capacity
            if (capacity >= height) != (expected == 'sat'):
                raise ValueError(f'Independent capacity disagrees on {name}')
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
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(SEED))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), generated_sources=io.binding(panel),
                sources={f:io.sha(f) for f in FILES}, seed=SEED, limits=vars(packed.Limits()),
                design='Retain all 858 inherited signed inputs and compare both portfolios on 45 new controls. '
                       'Independently solve the extracted exclusion graphs, verify single-clause repairs, and '
                       'test three contact vertices that either preserve capacity or cost one place.')
    for key in ('manifest','protocol','build','proofs'):
        spec['parent_'+key] = io.binding(PARENT/(key+'.json'))
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             two_contact_cycles={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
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
                 patch.object(rule,'detach',side_effect=AssertionError('cold attachment discovery')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
