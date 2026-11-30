"""Compare and independently replay two-resource decisions on raw signed CNFs."""
from collections import Counter
from contextlib import ExitStack
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_joint_occupancy as rule
from experiments import measure_cnf_exceptional_resource as old

io, packed = old.io, old.packed
PARENT = Path('experiments/results/cnf-exceptional-resource')
FILES = ('experiments/cnf_joint_occupancy.py', 'experiments/measure_cnf_joint_occupancy.py',
         'solver/test_cnf_joint_occupancy.py')


def fresh_panel(seed):
    stars = [(0, 0, 1), (0, 0, 2), (1, 3, 4), (1, 3, 5)]
    triangle = [(0, 0, 1), (0, 0, 2), (0, 1, 2)]
    for width in (6, 9, 11):
        shapes = [
            ('joint', 'centers-needed', 3, stars + [(2, 0, 3)], 'unsat'),
            ('joint', 'ordinary-disjoint', 3, stars + [(2, 6, 7)], 'sat'),
            ('joint', 'shared-triples', 4, triangle + [(1, 2, 3), (1, 2, 4), (1, 3, 4)], 'unsat'),
            ('joint', 'disjoint-triples', 4, triangle + [(1, 3, 4), (1, 3, 5), (1, 4, 5)], 'sat'),
            ('third', 'three-competing-stars', 3,
             [(c, 0, 2*c+i) for c in range(3) for i in (1, 2)], 'unsat'),
            ('third', 'three-disjoint-pairs', 3,
             [(c, 2*c, j) for c in range(3) for j in (2*c+1, 6)], 'sat'),
        ]
        for i, (group, name, extra, holes, expected) in enumerate(shapes):
            h = width + extra
            source = old.parent.generated(width, h, holes, seed + 100*width+i)
            yield group, f'{h}x{width}-{name}', source, expected
    for blocks in (2, 4, 6, 8, 10, 12):
        h = 2 * blocks
        holes = [(col, a, b) for col in (0, 1) for a, b in combinations(range(h), 2)
                 if a // 2 != b // 2]
        source = old.parent.generated(3, h, holes, seed + blocks)
        yield 'blocks', f'two-matchings-{blocks}', source, 'sat'


def cases(spec):
    parent_protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    for group, name, source, expected, ancestor in old.cases(parent_protocol):
        if old.parent.digest(source) != baseline[name]['source']:
            raise ValueError('Parent source mismatch')
        yield group, name, source, expected, baseline[name], ancestor
    binding = spec['generated_sources']
    if io.sha(binding['path']) != binding['sha256']:
        raise ValueError('Fresh source mismatch')
    with gzip.open(binding['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def inherited(spec):
    return io.bound(spec['parent_proofs']), io.bound(io.bound(spec['parent_protocol'])['parent_proofs'])


def prior_payload(name, baseline, ancestor, parents):
    if baseline['stored'] == 'new':
        return parents[0][name]
    if baseline['stored'] == 'parent':
        return old.parent_payload(name, ancestor, parents[1])
    raise ValueError('Missing parent evidence')


def trial(source, expected, try_coloring=True):
    meter = packed.Meter()
    start = perf_counter()
    row = dict(verdict='open')
    proof = None
    try:
        mode, proof = rule.propose(source, meter, try_coloring=try_coloring)
        row.update(mode=mode, discovery_work=meter.work, discovery_seconds=perf_counter()-start)
        if proof is not None:
            tick = perf_counter()
            verdict = rule.check(source, proof, meter)
            if verdict != expected:
                raise ValueError('Control disagreement')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'],
                       check_seconds=perf_counter()-tick)
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-start,
               joins=meter.counts['occupancy_join'], classes=meter.counts['residual_classes'],
               matching_calls=meter.counts['joint_matching_call'])
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    parents = inherited(spec)
    for group, name, source, expected, baseline, ancestor in cases(spec):
        row, proof = trial(source, expected)
        rows[name] = row
        row.update(group=group, expected=expected, source=old.parent.digest(source))
        before = baseline if baseline is not None else old.trial(source, expected)[0]
        row['previous'] = {key: before[key] for key in ('verdict', 'work', 'peak', 'seconds')}
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if baseline and 'stored' in baseline and prior_payload(name, baseline, ancestor, parents) == payload:
                row['stored'] = 'parent'
            else:
                row['stored'] = 'new'
                new[name] = payload
        if group == 'blocks':
            row['without_coloring'], _ = trial(source, expected, try_coloring=False)
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start,
             rss_bytes=io.rss(), new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    new = io.load(dest/'proofs.json')
    parents = inherited(spec)
    checked, counts = {}, {}
    for group, name, source, expected, baseline, ancestor in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if row['verdict'] == 'open':
            if name in new or 'stored' in row:
                raise ValueError('Evidence recorded for open input')
            continue
        tick = perf_counter()
        payload = new.pop(name) if row['stored'] == 'new' else prior_payload(name, baseline, ancestor, parents)
        if payload['source'] != old.parent.digest(source):
            raise ValueError('Wrong source for replay')
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        verdict = rule.check(source, payload['evidence'], meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Cold replay disagreement')
        checked[name] = old.parent.ledger(meter, tick)
    if new:
        raise ValueError('Unconsumed evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113013
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                seed=seed, limits=vars(packed.Limits()), sources={f: io.sha(f) for f in FILES},
                design='Run the clause-only policy on all 246 parent inputs and 24 new shuffled signed '
                       'formulas. Compare with the preceding one-resource procedure. Test competition for '
                       'ordinary holes, three exceptional columns, and disconnected two-column instances. '
                       'Disable bipartite coloring on the disjoint-pair stress family. Charge checking.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             joint_occupancy={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
            with ExitStack() as stack:
                for module, names in ((rule, ('propose', 'layout', 'bipartite_split', 'occupancy_family', 'residuals')),
                                      (rule.previous, ('conditioned',)), (rule.matching, ('select_pairs',)),
                                      (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
