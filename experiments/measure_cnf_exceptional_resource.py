"""Measure exceptional resource conditioning, matching reuse, and independent replay."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_exceptional_resource as policy
from experiments import measure_cnf_rectangle_matching as parent

io, packed = parent.io, parent.packed
PARENT = Path('experiments/results/cnf-rectangle-matching')
SOURCES = ('experiments/cnf_exceptional_resource.py','experiments/measure_cnf_exceptional_resource.py',
           'solver/test_cnf_exceptional_resource.py')


def fresh_panel(seed):
    star = [(0,0,1),(0,0,2),(0,0,3)]
    triangle = [(0,0,1),(0,0,2),(0,1,2)]
    for w in (6,9,11):
        shapes = [
            ('competing-star',2,star+[(1,0,4)],'unsat'),
            ('free-star',2,star+[(1,2,4)],'sat'),
            ('competing-triangle',3,triangle+[(1,1,3)],'unsat'),
            ('free-triangle',3,triangle+[(1,3,4)],'sat'),
            ('two-stars',2,star+[(1,0,4),(1,0,5)],'unsat'),
            ('two-free-pairs',2,[(0,0,1),(0,0,2),(1,3,4),(1,3,5)],'sat'),
            ('no-exclusions',3,[(0,a,b) for a,b in combinations(range(w+3),2)],'sat'),
            ('two-separated-cliques',2,[(0,a,b) for a,b in combinations(range(w+2),2)
                                       if a%2 != b%2],'unsat'),
        ]
        for i,(pattern,excess,holes,expected) in enumerate(shapes):
            h = w + excess
            yield 'mixed', f'{h}x{w}-{pattern}', parent.generated(w,h,holes,seed+100*w+i), expected
    # A pair or pentagon block forbids its cycle edges, with no interblock exclusions.
    # Each block permits one or two occupants respectively. Ask for exactly one more.
    for block, sizes in ((2,(4,8,12,13)),(5,(2,3,4,5,6))):
        for count in sizes:
            h = block * count
            w = h - (block//2) * count
            holes = [(0,a,b) for a,b in combinations(range(h),2)
                     if a//block != b//block or (b-a)%block not in (1,block-1)]
            yield 'clique', f'cycle-{block}-{count}', parent.generated(w,h,holes,seed+1000*block+count),'unsat'


def cases(spec):
    old_rows = io.bound(spec['parent_build'])['cases']
    for group,n,source,expected,_ in parent.cases(io.bound(spec['parent_protocol'])):
        previous = old_rows[n]
        if previous['source'] != parent.digest(source):
            raise ValueError('Wrong parent source')
        yield group,n,source,expected,previous
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Frozen controls changed')
    with gzip.open(panel['path'],'rt') as stream:
        for group,n,source,expected in json.load(stream):
            yield group,n,source,expected,None


def trial(source, expected, rule=policy, **options):
    meter = packed.Meter()
    start = perf_counter()
    mode, proof, verdict = None, None, 'open'
    row = {}
    try:
        mode, proof = rule.propose(source,meter,**options)
        row.update(mode=mode, discovery_work=meter.work, discovery_seconds=perf_counter()-start)
        if proof is not None:
            check_start = perf_counter()
            verdict = rule.check(source,proof,meter)
            row.update(check_work=meter.work-row['discovery_work'], check_seconds=perf_counter()-check_start)
            if verdict != expected:
                raise ValueError('Control verdict disagreement')
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(verdict=verdict,work=meter.work,peak=meter.peak,seconds=perf_counter()-start,
               cover_nodes=meter.counts['cover_nodes'],hits=meter.counts['residual_hit'],
               misses=meter.counts['residual_miss'])
    return row,proof


def parent_payload(name, row, proofs):
    return io.bound(row['archived']) if 'archived' in row else proofs[name]


def build(dest,spec):
    start = perf_counter()
    earlier_proofs = io.bound(spec['parent_proofs'])
    results, proofs = {}, {}
    for group,n,source,expected,previous in cases(spec):
        if previous is None:
            baseline,_ = trial(source,expected,policy.matching)
        else:
            baseline = dict(verdict=previous['verdict'],**previous['total'])
        row,proof = trial(source,expected)
        row.update(group=group,expected=expected,source=parent.digest(source),baseline=baseline)
        results[n] = row
        if proof is not None:
            payload = dict(source=row['source'],evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if previous and previous['verdict'] != 'open' and parent_payload(n,previous,earlier_proofs) == payload:
                row['stored'] = 'parent'
            else:
                row['stored'] = 'new'
                proofs[n] = payload
        if row['cover_nodes'] or row.get('mode') == 'exception-capacity':
            for key,options in (('cover_only',dict(try_capacity=False)),('no_cache',dict(try_capacity=False,reuse=False))):
                alt,other = trial(source,expected,**options)
                if key == 'cover_only':
                    cover_proof = other
                elif other is not None and cover_proof is not None and other != cover_proof:
                    raise ValueError('Cache changed a cover or a model')
                row[key] = alt
    io.write(dest/'proofs.json',proofs)
    io.write(dest/'build.json',dict(cases=results,seconds=perf_counter()-start,rss_bytes=io.rss(),
             new_count=len(proofs),new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest,spec):
    start = perf_counter()
    results = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    old_proofs = io.bound(spec['parent_proofs'])
    counts,checked = {},{}
    for group,n,source,expected,previous in cases(spec):
        row = results[n]
        counts.setdefault(group,Counter())[row['verdict']] += 1
        if row['verdict'] == 'open':
            if n in proofs or 'stored' in row:
                raise ValueError('Unresolved input has a retained verdict')
            continue
        tick = perf_counter()
        payload = parent_payload(n,previous,old_proofs) if row['stored']=='parent' else proofs.pop(n)
        if payload['source'] != parent.digest(source):
            raise ValueError('Conflicting source digest')
        meter = packed.Meter()
        meter.reserve(policy.evidence_words(payload['evidence']))
        verdict = policy.check(source,payload['evidence'],meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Replay disagreement')
        checked[n] = parent.ledger(meter,tick)
    assert not proofs
    io.write(dest/'replay.json',dict(cases=checked,counts=counts,seconds=perf_counter()-start,rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113012
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(),mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'),parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'),parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'),sources={f:io.sha(f) for f in SOURCES},
                generated_sources=io.binding(panel),seed=seed,limits=vars(packed.Limits()),
                design='Recheck all 213 preceding inputs. Compare fresh source-only procedures on signed '
                       'single- and double-exception mixtures and clique thresholds from disjoint pairs and '
                       'pentagons. Ablate the greedy capacity certificate and residual cache. Both procedures '
                       'receive raw clauses and the same logical limits including answer checks.')
    io.write(dest/'protocol.json',spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable,'-m',__spec__.name,str(dest),phase],check=True)
    assert all(io.sha(f)==digest for f,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'],source_fingerprints=spec['sources'],
             exceptional_resource={s:io.binding(dest/(s+'.json')) for s in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(p)==digest for p,digest in spec['sources'].items())
        if sys.argv[2]=='build':
            build(dest,spec)
        elif sys.argv[2]=='replay':
            with patch.object(policy,'propose',side_effect=AssertionError('cold discovery')), \
                 patch.object(policy,'layout',side_effect=AssertionError('cold recognition')), \
                 patch.object(policy,'conditioned',side_effect=AssertionError('cold conditioning')), \
                 patch.object(policy.matching,'augment',side_effect=AssertionError('cold matching')), \
                 patch.object(policy.prior,'solve_cell',side_effect=AssertionError('cold search')):
                replay(dest,spec)
        else:
            raise ValueError('Unknown phase')
