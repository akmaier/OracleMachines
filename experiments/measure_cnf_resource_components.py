"""Measure component packing, verify its certificates cold and compare factorization and reuse."""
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

from experiments import cnf_resource_components as rule
from experiments import measure_cnf_star_resources as old

io, packed = old.io, old.packed
rectangles = old.rectangles
PARENT = Path('experiments/results/cnf-star-resources')
FILES = ('experiments/cnf_resource_components.py', 'experiments/measure_cnf_resource_components.py',
         'solver/test_cnf_resource_components.py')


def fresh_panel(seed):
    for count in (2, 3, 4, 5, 6):
        w, h = 3 * count, 6 * count
        holes, bridges = [], []
        for i in range(count):
            a, c = 6*i, 3*i
            holes.extend([(c, a, a+1), (c, a+2, a+3), (c+1, a+4, a+5),
                          (c+2, a+4, a+5), (c+1, a, a+1)])
            if i + 1 < count:
                bridges.append((c+1, a+6, a+7))
        for j, (label, extra) in enumerate((('independent', []), ('chain', bridges))):
            for broken in (False, True):
                options = holes + extra
                if broken:
                    options = [e for e in options if e != (1, 0, 1)]
                name = f'{label}-{count}-' + ('deficit' if broken else 'perfect')
                yield label, name, rectangles.generated(w, h, options, seed + 100*count + 2*j + broken), ('unsat' if broken else 'sat')
    for w in (6, 9, 11):
        holes = [(c, a, b) for c, group in enumerate(((0, 1, 2, 3), (2, 3, 4, 5), (6, 7, 8)))
                 for a, b in combinations(group, 2)]
        for excess, expected in ((6, 'sat'), (7, 'unsat')):
            yield 'quartet', f'quartet-{w}-{excess}', rectangles.generated(w, w+excess, holes, seed+1000*w+excess), expected


def cases(spec):
    protocol = io.bound(spec['parent_protocol'])
    baseline = io.bound(spec['parent_build'])['cases']
    new = io.bound(spec['parent_proofs'])
    for group, name, source, expected, _, ancestor_payload in old.cases(protocol):
        row = baseline[name]
        if rectangles.digest(source) != row['source']:
            raise ValueError('Parent source mismatch')
        evidence = None
        if row.get('stored') == 'new':
            evidence = new[name]
        elif row.get('stored') == 'parent':
            evidence = ancestor_payload
        yield group, name, source, expected, row, evidence
    panel = spec['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Frozen fresh panel changed')
    with gzip.open(panel['path'], 'rt') as stream:
        for group, name, source, expected in json.load(stream):
            yield group, name, source, expected, None, None


def trial(source, expected, **options):
    meter = packed.Meter()
    start = perf_counter()
    row = dict(verdict='open')
    proof = None
    try:
        mode, proof = rule.propose(source, meter, **options)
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
               components=meter.counts['packing_component'], reuses=meter.counts['packing_reuse'],
               transitions=meter.counts['packing_transition'])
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
        if group in ('independent', 'chain', 'collision', 'triple', 'quartet'):
            row['without_reuse'], _ = trial(source, expected, reuse=False)
            row['without_components'], _ = trial(source, expected, factor=False, reuse=False)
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
    seed = 2026113018
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare on all 294 inherited inputs and 26 fresh signed unlabelled controls. Link '
                       'otherwise independent packing blocks with a bridge chain, remove one essential option, '
                       'and test overlapping four-way occupancies. Disable template reuse and component splitting '
                       'in separate runs. Use a single logical budget including verification.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             resource_components={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'layout', 'optimize', 'options', 'describe', 'components')),
                                      (rule.previous, ('propose', 'layout')),
                                      (rule.matching, ('select_pairs',)), (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
