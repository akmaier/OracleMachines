"""Benchmark the star-resource criterion and independently replay retained evidence."""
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

from experiments import cnf_star_resources as rule
from experiments import measure_cnf_joint_occupancy as old

io, packed = old.io, old.packed
rectangles = old.old.parent
PARENT = Path('experiments/results/cnf-joint-occupancy')
FILES = ('experiments/cnf_star_resources.py', 'experiments/measure_cnf_star_resources.py',
         'solver/test_cnf_star_resources.py')


def fresh_panel(seed):
    for w in (6, 9, 11):
        ring = [(c, c, w+i) for c in range(w) for i in (c, (c+1) % w)]
        short = [(c, c, w+i) for c in range(w) for i in (c % (w-1), (c+1) % (w-1))]
        split = [(c, min(c, i), max(c, i)) for c in range(w) for i in range(2*w) if c != i]
        common = [(c, 0, i) for c in range(w) for i in range(1, w+2)]
        # Each four-demand block must obtain two double uses on its two resources.
        collision = []
        for j in range(3):
            a, c = 4*j, 2*j
            collision.extend([(c, a, a+1), (c, a+2, a+3), (c+1, a, a+2)])
            if j:
                collision.append((c+1, a+2, a+3))
        collision.extend((c, 2*c, 2*c+1) for c in range(6, w))
        triangles = [(c, a, b) for c in range(3) for a, b in combinations(range(3*c, 3*c+3), 2)]
        overlap = [(c, 5 if c == 2 and a == 6 else a, b) for c, a, b in triangles]
        shapes = [
            ('stars', 'ring-perfect', 2*w, ring, 'sat'),
            ('stars', 'ring-deficit', 2*w, short, 'unsat'),
            ('stars', 'split-distinct', 2*w, split, 'sat'),
            ('stars', 'split-common', w+2, common, 'unsat'),
            ('collision', 'single-support', 2*w, collision, 'unsat'),
            ('collision', 'extra-support', 2*w, collision + [(1, 2, 3)], 'sat'),
            ('triple', 'shared-demand', w+6, overlap, 'unsat'),
            ('triple', 'disjoint-demands', w+6, triangles, 'sat'),
        ]
        for i, (group, label, h, holes, expected) in enumerate(shapes):
            yield group, f'{h}x{w}-{label}', rectangles.generated(w, h, holes, seed + 100*w+i), expected


def cases(spec):
    protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    new = io.bound(spec['parent_proofs'])
    ancestors = old.inherited(protocol)
    for group, name, source, expected, parent, ancestor in old.cases(protocol):
        row = baseline[name]
        if rectangles.digest(source) != row['source']:
            raise ValueError('Parent source mismatch')
        evidence = None
        if row.get('stored') == 'new':
            evidence = new[name]
        elif row.get('stored') == 'parent':
            evidence = old.prior_payload(name, parent, ancestor, ancestors)
        yield group, name, source, expected, row, evidence
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Frozen fresh panel changed')
    with gzip.open(panel['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def trial(source, expected):
    meter = packed.Meter()
    start = perf_counter()
    row = dict(verdict='open')
    proof = None
    try:
        mode, proof = rule.propose(source, meter)
        row.update(mode=mode, discovery_work=meter.work, discovery_seconds=perf_counter()-start)
        if proof is not None:
            tick = perf_counter()
            verdict = rule.check(source, proof, meter)
            if verdict != expected:
                raise ValueError('Wrong construction verdict')
            row.update(verdict=verdict, check_work=meter.work-row['discovery_work'], check_seconds=perf_counter()-tick)
    except packed.LimitReached as stop:
        row.update(stop=stop.resource, required=stop.required, stage='check' if proof is not None else 'discovery')
        proof = None
    row.update(work=meter.work, peak=meter.peak, seconds=perf_counter()-start,
               matching_calls=meter.counts['star_matching'], union_edges=meter.counts['star_pair'],
               occupancy_joins=meter.counts['occupancy_join'])
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        row, proof = trial(source, expected)
        if before is None:
            before, _ = old.trial(source, expected)
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k: before[k] for k in ('verdict', 'work', 'peak', 'seconds')})
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if payload == inherited:
                row['stored'] = 'parent'
            else:
                row['stored'] = 'new'
                new[name] = payload
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    new = io.load(dest/'proofs.json')
    counts, checked = {}, {}
    for group, name, source, expected, _, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if row['verdict'] == 'open':
            if 'stored' in row or name in new:
                raise ValueError('Unexpected evidence for open input')
            continue
        tick = perf_counter()
        payload = new.pop(name) if row['stored'] == 'new' else inherited
        if payload['source'] != rectangles.digest(source):
            raise ValueError('Wrong evidence binding')
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        verdict = rule.check(source, payload['evidence'], meter)
        if verdict != row['verdict'] or verdict != expected:
            raise ValueError('Cold replay disagreement')
        checked[name] = rectangles.ledger(meter, tick)
    if new:
        raise ValueError('Unused retained evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113017
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare the new source procedure and the previous two-column policy on all 270 parent '
                       'inputs and 24 new signed shuffled rectangles. Inject disconnected stars, conflicting '
                       'pair supports and triple occupancies. Include recognition and verification in each budget.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             star_resources={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'layout', 'possible_degrees')),
                                      (rule.previous, ('propose', 'occupancy_family', 'layout')),
                                      (rule.matching, ('select_pairs',)), (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
