"""Measure single-pair splits, shared matchings and independent branch certificates."""
from collections import Counter
from itertools import combinations
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_pair_resource_split as rule
from experiments import measure_cnf_pair_resource_matching as old

io, packed = old.io, old.packed
rectangles = old.rectangles
PARENT = Path('experiments/results/cnf-pair-resource-matching')
FILES = ('experiments/cnf_pair_resource_split.py', 'experiments/measure_cnf_pair_resource_split.py',
         'solver/test_cnf_pair_resource_split.py')


def fresh_panel(seed):
    for k in (4, 8, 12, 16, 20, 24):
        a = 2*k
        for group in ('middle', 'arms'):
            for repaired in (False, True):
                holes = {(j, 2*i, 2*i+1) for i in range(k) for j in (i, (i+1) % k)}
                if group == 'middle':
                    # Only the middle type can use a spare resource after repair.
                    width = k + 3
                    holes.update((j, a+i, a+i+1) for j in range(k) for i in range(3))
                    if repaired:
                        holes.add((k, a+1, a+2))
                else:
                    # At saturation both outer types are compulsory and compete.
                    width = k + 2
                    holes.update(((k, a, a+1), (k, a+2, a+3), (k+1, a+1, a+2)))
                    if repaired:
                        holes.add((k+1, a+2, a+3))
                kind = 'repaired' if repaired else 'conflict'
                seed += 1
                yield group, f'{group}-{k}-{kind}', rectangles.generated(
                    width, 2*k+4, sorted(holes), seed), ('sat' if repaired else 'unsat')
    for k in (3, 6, 9, 12, 16):
        for repaired in (False, True):
            holes = [(j, 2*i, 2*i+1) for i in range(k) for j in range(k)]
            for block in (0, 1):
                a, c = 2*k + 4*block, k + 2*block
                holes.extend(((c, a, a+1), (c, a+2, a+3), (c+1, a+1, a+2)))
                if block or repaired:
                    holes.append((c+1, a+2, a+3))
            kind = 'repaired' if repaired else 'conflict'
            seed += 1
            yield 'two-pivots', f'two-pivots-{k}-{kind}', rectangles.generated(
                k+4, 2*k+8, holes, seed), ('sat' if repaired else 'unsat')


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


def trial(source, expected, *, reuse=True):
    meter = packed.Meter()
    start = perf_counter()
    row = dict(verdict='open')
    proof = None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse)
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
               branches=meter.counts['split_branch'], augmentations=meter.counts['split_augmentation'],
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
        if group in ('overlap', 'middle', 'arms'):
            row['without_shared_matching'], _ = trial(source, expected, reuse=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def reference_check(source, proof):
    """Expand both restrictions into raw CNFs and check ordinary capacity cores."""
    matrix = proof['matrix']
    pairs = [tuple(p) for p in proof['pairs']]
    height, width = len(matrix), len(matrix[0])
    canonical = set(rule.prior.capacity.canonical(source, Counter()))
    if (any(tuple(sorted(row)) not in canonical for row in matrix)
            or len({abs(v) for row in matrix for v in row}) != height * width):
        raise ValueError('Reference checker found an invalid demand matrix')
    actual = {}
    for a, b in combinations(range(height), 2):
        for j in range(width):
            clause = tuple(sorted((-matrix[a][j], -matrix[b][j])))
            if clause not in canonical:
                actual.setdefault((a, b), []).append(j)
    # Check that a model using the pivot can never also select a rival. With
    # a single choice per row, the only other possibility would be a triple.
    pivot = pairs[-1]
    if set(actual) - set(pairs):
        raise ValueError('Reference checker found an unbound pair')
    for a, b in actual:
        if (a, b) != pivot and set((a, b)) & set(pivot):
            third = next(iter(set((a, b)) - set(pivot)))
            for j in set(actual[a, b]) & set(actual.get(pivot, ())):
                other = pivot[1] if pivot[0] in (a, b) else pivot[0]
                if j in actual.get(tuple(sorted((third, other))), ()):
                    raise ValueError('Pivot and rival can form a triple')
    for branch, submitted in enumerate(proof['covers']):
        eligible = set(pairs[:-1]) if branch == 0 else {p for p in pairs if p == pivot or set(p).isdisjoint(pivot)}
        if len({v for p in eligible for v in p}) != 2 * len(eligible):
            raise ValueError('Reference branch has overlapping pairs')
        added = [[-matrix[a][j], -matrix[b][j]] for (a, b), js in actual.items()
                 if (a, b) not in eligible for j in js]
        domains = {p: actual.get(p, []) for p in eligible}
        bound = {pairs[i] for i in submitted['pairs']}, set(submitted['columns'])
        core = rule.previous.capacity_core(matrix, domains, bound, packed.Meter())
        if rule.prior.capacity.check(source + added, core)['answer'] is not False:
            raise ValueError('Reference branch core failed')


def replay(dest, spec):
    start = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    new = io.load(dest/'proofs.json')
    counts, checked = {}, {}
    reference_branches = 0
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
        if row.get('mode') == 'split-pair-deficit':
            reference_check(source, payload['evidence'])
            reference_branches += 2
    if new:
        raise ValueError('Unused retained evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_branches=reference_branches, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026113022
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare on all 386 inherited inputs and 34 fresh signed controls. Force the middle '
                       'or outer pair choices and introduce a second independent overlap. Compare common-prefix '
                       'matching reuse with rebuilding. Cold-check decisions and expand every split deficit into '
                       'two ordinary capacity proofs checked against their branch clauses.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             pair_resource_split={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'find_split', 'solve_split', 'cover')),
                                      (rule.components, ('layout',)),
                                      (rule.previous, ('propose', 'pair_domains', 'match_resources')),
                                      (rule.previous.frontier, ('propose', 'evidence', 'optimize')),
                                      (rule.matching, ('augment', 'select_pairs')), (rule.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
