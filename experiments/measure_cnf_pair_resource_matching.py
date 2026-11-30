"""Measure pair-to-resource matching and independently replay the resulting capacity cores."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_pair_resource_matching as rule
from experiments import measure_cnf_resource_frontier as old

io, packed = old.io, old.packed
rectangles = old.rectangles
PARENT = Path('experiments/results/cnf-resource-frontier')
FILES = ('experiments/cnf_pair_resource_matching.py', 'experiments/measure_cnf_pair_resource_matching.py',
         'solver/test_cnf_pair_resource_matching.py')


def fresh_panel(seed):
    # p pair types plus two rows without sharing. The target is p - slack.
    for p in (8, 14, 22, 28, 32):
        k = p // 2
        for slack in (0, 2):
            for deficit in (False, True):
                loss = slack + deficit
                holes = [(j, 2*i, 2*i+1) for i in range(p)
                         for j in range(k-loss if i < k else p)]
                seed += 1
                kind = 'deficit' if deficit else 'enough'
                yield 'hall', f'hall-{p}-slack-{slack}-{kind}', rectangles.generated(
                    p+2+slack, 2*p+2, holes, seed), ('unsat' if deficit else 'sat')
    # The last pair touches the first. Without the repair one row cannot double.
    for p in (4, 8, 12, 16, 20, 24):
        for repaired in (False, True):
            holes = []
            for j in range(p):
                for step in range(p-1):
                    i = (j+step) % p
                    a = 0 if i == p-1 else 2*i
                    holes.append((j, a, 2*i+1))
            if repaired:
                holes.append((p-1, 2*p-2, 2*p-1))
            seed += 1
            kind = 'repaired' if repaired else 'conflict'
            yield 'overlap', f'overlap-{p}-{kind}', rectangles.generated(
                p, 2*p, holes, seed), ('sat' if repaired else 'unsat')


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
               matching_routes=meter.counts['pair_resource_route'], cover_work=meter.counts['cover_edge'],
               frontier_transitions=meter.counts['frontier_transition'])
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
    reference_cores = 0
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
        if row.get('mode') == 'pair-resource-deficit':
            # Additional compatibility check with the original, unmetered checker.
            if rule.prior.capacity.check(source, payload['evidence'])['answer'] is not False:
                raise ValueError('Original capacity checker disagrees')
            reference_cores += 1
    if new:
        raise ValueError('Unused retained evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_cores=reference_cores, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113021
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare on 354 inherited signed inputs and 32 fresh unlabelled controls. Vary Hall '
                       'shortages and spare capacity, then break the disjoint-pair condition by one overlap. '
                       'Charge recognition, construction and verification to one budget. Cold-replay each answer '
                       'and also submit every new matching-derived deficit to the original capacity checker.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             pair_resource_matching={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'pair_domains', 'match_resources', 'capacity_core')),
                                      (rule.components, ('layout',)),
                                      (rule.frontier, ('propose', 'evidence', 'optimize')),
                                      (rule.matching, ('augment', 'select_pairs')), (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
