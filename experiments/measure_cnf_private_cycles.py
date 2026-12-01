"""Measure source-bound capacities of disjoint odd exclusion cycles."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_private_cycles as rule
from experiments import measure_cnf_private_columns as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-private-columns')
FILES = ('experiments/cnf_private_cycles.py', 'experiments/measure_cnf_private_cycles.py',
         'solver/test_cnf_private_cycles.py')
SEED = 2026120111


def shape(kind, length, variant):
    """Use a cycle, a union of cycles, or two cycles joined by one exclusion."""
    # Components in one list belong to the same private column.
    if kind == 'single':
        columns = [[length]*4]
    elif kind == 'mixed':
        columns = [[length, 2, 2, 2, 2, 1], [1]*3, [1]*3]
    elif kind == 'two':
        columns = [[length, 5], [3, length], [1]*3]
    elif kind == 'bridge':
        columns = [[length, length], [1]*3, [1]*3]
    else:
        raise ValueError('Unknown shape')
    offset, savings, holes = 0, 0, []
    for j, sizes in enumerate(columns):
        start = offset
        forbidden = set()
        alpha = 0
        for n in sizes:
            if n > 1:
                forbidden.update((offset+i, offset+i+1) for i in range(n-1))
            if n > 2:
                forbidden.add((offset, offset+n-1))
            alpha += max(1,n//2)
            offset += n
        if j == 0:
            if kind == 'bridge':
                forbidden.add((0,length))
            if variant == 'repair':
                forbidden.remove((0,1))
        savings += alpha-1
        holes.extend((j,a,b) for a,b in combinations(range(start,offset),2) if (a,b) not in forbidden)
    return offset-savings-int(variant != 'enough'), offset, holes


def fresh_panel(seed):
    for kind, lengths in [('single',(3,5,7)), ('mixed',(3,5,7)), ('two',(5,7)), ('bridge',(5,7,11))]:
        for length in lengths:
            seed += 1
            for variant in ('enough','short','repair'):
                w,h,holes = shape(kind,length,variant)
                name = f'rings-{kind}-{length}-{variant}'
                yield 'rings-'+kind,name,rectangles.generated(w,h,holes,seed),'unsat' if variant=='short' else 'sat'


def cases(spec):
    protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    new = io.bound(spec['parent_proofs'])
    for group, name, source, expected, _, ancestor in old.cases(protocol):
        before = baseline[name]
        if rectangles.digest(source) != before['source']:
            raise ValueError('Inherited source changed')
        stored = before.get('stored')
        payload = new[name] if stored == 'new' else ancestor
        yield group, name, source, expected, before, payload if stored else None
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Generated source changed')
    with gzip.open(panel['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def trial(source, expected, **options):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, **options)
        row.update(mode=mode, discovery_work=meter.work)
        if proof is not None:
            verdict = rule.check(source, proof, meter)
            if verdict != expected:
                raise ValueError('Verdict differs from expected')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'])
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick)
    row.update(rings=meter.counts['certified_private_cycle'],
               cycle_rows=meter.counts['cycle_rows'],
               reconstructed_columns=meter.counts['recovered_private_column'],
               unsupported_components=meter.counts['unsupported_private_component'])
    if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
        rings = [len(cycle) for cycle in proof['cycles']]
        bound = len(proof['groups']) + sum(n//2 for n in rings)
        row.update(cycle_lengths=rings, capacity=bound, demands=len(proof['demands']),
                   unrounded_pair_cover=bound+len(rings))
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        if name in rows:
            raise ValueError('Duplicate case name')
        row, proof = trial(source, expected)
        if before is None:
            before, _ = old.trial(source, expected)
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k: before[k] for k in ('verdict', 'work', 'peak')})
        if before['verdict'] != 'open' and before['verdict'] != row['verdict']:
            raise ValueError(f'Previously decided source lost: {name} {row}')
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if payload == inherited:
                row['stored'] = 'parent'
            else:
                new[name] = payload
                row['stored'] = 'new'
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked = {}, {}
    controls = 0
    short_clauses = None
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            controls += 1
            width = max(map(len, source))
            height = sum(len(raw)==width for raw in source)
            matrix = old.old.control_matrix(height, width, spec['seed']+1+(controls-1)//3)
            if (old.reference_capacity(matrix,source) >= height) != (expected=='sat'):
                raise ValueError('Independent private capacity disagreement')
            if name.endswith('-short'):
                short_clauses = {tuple(sorted(c)) for c in source}
            elif name.endswith('-repair'):
                repaired = {tuple(sorted(c)) for c in source}
                if len(short_clauses-repaired) != 1 or repaired-short_clauses:
                    raise ValueError('Repair is not a single exclusion deletion')
                short_clauses = None
        if row['verdict'] == 'open':
            if 'stored' in row or name in new:
                raise ValueError('Unexpected open evidence')
            continue
        tick = perf_counter()
        payload = new.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Wrong source for proof')
        proof, meter = payload['evidence'], packed.Meter()
        meter.reserve(rule.evidence_words(proof))
        verdict = rule.check(source, proof, meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter, tick)
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts,
                                      reference_controls=controls, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = SEED
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Retain all 789 inherited sources. Compare 33 signed controls with the previous policy. '
                       'Use matched short and repaired sources, verify their one-clause difference, and independently '
                       'enumerate the small exclusion components to check their thresholds.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             private_cycles={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
    io.write(dest/'manifest.json', dict(artifacts={str(p): io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        spec = io.load(dest/'protocol.json')
        assert all(io.sha(f) == digest for f, digest in spec['sources'].items())
        if sys.argv[2] == 'build':
            build(dest, spec)
        elif sys.argv[2] == 'replay':
            with patch.object(rule,'local_packing',side_effect=AssertionError('cold local optimization')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule,'layout',side_effect=AssertionError('cold layout')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
