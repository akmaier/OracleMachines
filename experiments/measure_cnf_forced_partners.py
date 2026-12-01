"""Measure saturation-based partner forcing and replay evidence from signed clauses."""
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

from experiments import cnf_forced_partners as rule
from experiments import measure_cnf_component_matching as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-component-matching')
FILES = ('experiments/cnf_forced_partners.py', 'experiments/measure_cnf_forced_partners.py',
         'solver/test_cnf_forced_partners.py')


def path_shape(k, h, kind):
    """Attach an even demand path to a dense block by one supporting resource."""
    width, offset = k + h, 2 * k
    height = 2 * width - (kind == 'slack')
    holes = [(j, 2*i, 2*i+1) for i in range(k) for j in range(k)]
    for i in range(h):
        a = offset + 2*i
        col = k+i if i < h-1 or kind == 'repaired' else width-2
        if a+1 < height and not (kind == 'odd-paths' and i == h//2):
            holes.append((col, a, a+1))
        if i < h-1:
            holes.append((k+i, a+1, a+2))
    # Even the colliding controls retain a sharing option on the final resource.
    holes.extend(((0, offset+1, offset+2), (width-1, offset+1, offset+2)))
    if kind == 'triangle':
        holes.append((width-2, height-3, height-1))
    if kind.startswith('cycle-'):
        holes.append((width-1 if kind == 'cycle-repaired' else width-2, offset, height-1))
    return width, height, holes


def fresh_panel(seed):
    for k, h in ((4, 4), (8, 5), (12, 6), (16, 7), (20, 8)):
        for kind in ('conflict', 'repaired', 'odd-paths', 'slack', 'triangle', 'cycle-conflict', 'cycle-repaired'):
            width, height, holes = path_shape(k, h, kind)
            expected = 'unsat' if kind in ('conflict', 'odd-paths', 'cycle-conflict') else 'sat'
            group = 'even-path' if kind in ('conflict', 'repaired') else 'cycle' if kind.startswith('cycle') else kind
            seed += 1
            yield group, f'path-{k}-{h}-{kind}', rectangles.generated(width, height, holes, seed), expected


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


def trial(source, expected):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter)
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
    row['peel_work'] = meter.counts['peel_pair']
    row['frontier_transitions'] = meter.counts['frontier_transition']
    return row, proof


def build(dest, spec):
    start = perf_counter()
    rows, new = {}, {}
    for group, name, source, expected, before, inherited in cases(spec):
        row, proof = trial(source, expected)
        if before is None:
            before, _ = old.trial(source, expected)
        row.update(group=group, expected=expected, source=rectangles.digest(source),
                   previous={k: before[k] for k in ('verdict', 'work', 'peak')})
        if before['verdict'] != 'open' and before['verdict'] != row['verdict']:
            raise ValueError('Previously decided source lost')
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


def reference_feasible(source, matrix):
    """Enumerate perfect demand pairings and test distinct resource assignments from scratch."""
    height, width = len(matrix), len(matrix[0])
    canonical = set(rule.previous.prior.capacity.canonical(source, Counter()))
    if (height != 2 * width or len({abs(v) for row in matrix for v in row}) != height * width
            or any(tuple(sorted(row)) not in canonical for row in matrix)):
        raise ValueError('Reference demand binding failed')
    neighbors = [set() for _ in matrix]
    support = {}
    for j in range(width):
        allowed = [set() for _ in matrix]
        for a, b in combinations(range(height), 2):
            if tuple(sorted((-matrix[a][j], -matrix[b][j]))) not in canonical:
                if allowed[a] & allowed[b]:
                    raise ValueError('Triple in reference source')
                allowed[a].add(b)
                allowed[b].add(a)
                neighbors[a].add(b)
                neighbors[b].add(a)
                support.setdefault((a, b), []).append(j)

    def can_assign(selected):
        owner = {}
        def place(pair, seen):
            for col in support[pair]:
                if col not in seen:
                    seen.add(col)
                    if col not in owner or place(owner[col], seen):
                        owner[col] = pair
                        return True
            return False
        return all(place(pair, set()) for pair in selected)

    def visit(live, selected):
        if not live:
            return can_assign(selected)
        a = min(live, key=lambda i: len(neighbors[i] & live))
        return any(visit(live - {a,b}, selected + [tuple(sorted((a,b)))]) for b in neighbors[a] & live)

    return visit(set(range(height)), [])


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked, references = {}, {}, 0
    for group, name, source, expected, _, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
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
        if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
            if reference_feasible(source, proof['matrix']):
                raise ValueError('Independent assignment exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120101
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Test leaf forcing before component decomposition on 458 inherited inputs and '
                       '35 new signed paths, odd path fragments, spare capacity, triples and even cycles. '
                       'Independently enumerate demand pairings on every new forced-partner refutation.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             forced_partners={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'forced_evidence', 'peel', 'sharing_graph')),
                                      (rule.components, ('layout', 'components')), (rule.pairs, ('match_resources',)),
                                      (rule.previous.frontier, ('optimize', 'evidence')),
                                      (rule.matching, ('augment',)), (rule.previous.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
