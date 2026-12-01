"""Measure compact private-column optima against the previous packing portfolio."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_private_columns as rule
from experiments import measure_cnf_triple_occupancy as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-triple-occupancy')
FILES = ('experiments/cnf_private_columns.py', 'experiments/measure_cnf_private_columns.py',
         'solver/test_cnf_private_columns.py')
SEED = 2026120110


def shape(count, kind, deficit):
    """Mix a private column with one isolated row and two disjoint sharing triangles."""
    forbidden = set()
    offset = optimum = 0
    for i in range(count):
        size, alpha, edges = 2, 1, [(0, 1)]
        if kind == 'fork':
            size, alpha, edges = 3, 2, [(0, 1), (0, 2)]
        if kind == 'even':
            size, alpha, edges = 4, 2, [(0, 1), (1, 2), (2, 3), (0, 3)]
        if kind == 'odd' and i == 0:
            size, alpha, edges = 5, 2, [(0, 1), (1, 2), (2, 3), (3, 4), (0, 4)]
        forbidden.update((offset+a, offset+b) for a,b in edges)
        offset += size
        optimum += alpha
    offset += 1
    optimum += 1
    if kind == 'repair':
        forbidden.remove((0, 1))
    height = offset + 6
    width = height - (optimum-1 + 4) - int(deficit)
    holes = [(0,a,b) for a,b in combinations(range(offset),2) if (a,b) not in forbidden]
    for j in (1,2):
        start = offset + 3*(j-1)
        holes.extend((j,a,b) for a,b in combinations(range(start,start+3),2))
    return width, height, holes


def fresh_panel(seed):
    for count in (4,8,11,15):
        for kind in ('pairs','fork','even','odd','repair'):
            for deficit in ((True,) if kind=='repair' else (False,True)):
                seed += 1
                w,h,holes = shape(count,kind,deficit)
                group = 'private-'+kind
                name = f'{group}-{count}-' + ('short' if deficit else 'enough')
                expected = 'unsat' if deficit and kind!='repair' else 'sat'
                yield group,name,rectangles.generated(w,h,holes,seed),expected


def reference_capacity(matrix, source):
    """Read the real clauses; enumerate subsets only within each small forbidden component."""
    raw = {tuple(sorted(set(r))) for r in source}
    height, width = len(matrix), len(matrix[0])
    if not all(tuple(sorted(row)) in raw for row in matrix):
        raise ValueError('Missing signed demand')
    savings, seen = 0, set()
    for col in zip(*matrix):
        allowed = {(a,b) for a,b in combinations(range(height),2)
                   if tuple(sorted((-col[a],-col[b]))) not in raw}
        live = {i for edge in allowed for i in edge}
        if not live:
            continue
        if seen & live:
            raise ValueError('Reference expects private supports')
        seen |= live
        neighbors = {a:{b for b in live if b!=a and tuple(sorted((a,b))) not in allowed} for a in live}
        optimum = 0
        while live:
            stack = [live.pop()]
            vertices = []
            while stack:
                a = stack.pop()
                vertices.append(a)
                unseen = neighbors[a] & live
                live.difference_update(unseen)
                stack.extend(unseen)
            optimum += next(s for s in reversed(range(len(vertices)+1))
                            if any(all(tuple(sorted(p)) in allowed for p in combinations(group,2))
                                   for group in combinations(vertices,s)))
        savings += optimum - 1
    return width + savings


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
    row.update(private_columns=meter.counts['combine_private_column'], pair_shortcuts=meter.counts['private_disjoint_pairs'],
               augmentations=meter.counts['private_augmentation'], odd_components_declined=meter.counts['private_odd_cycle'],
               enumerated_clique_work=meter.counts['extend_clique'])
    if proof is not None and row.get('mode') == 'private-column-deficit':
        row.update(demands=len(proof['demands']), capacity_classes=len(proof['groups']))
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
            raise ValueError('Previously decided source lost')
        if proof is not None:
            payload = dict(source=row['source'], evidence=proof)
            row['payload_bytes'] = len(io.encode(payload).encode())
            if payload == inherited:
                row['stored'] = 'parent'
            else:
                new[name] = payload
                row['stored'] = 'new'
        if group == 'private' or group.startswith('private-'):
            row['without_pair_shortcut'], _ = trial(source, expected, fast_pairs=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked = {}, {}
    controls = 0
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            controls += 1
            width = max(map(len, source))
            height = sum(len(raw)==width for raw in source)
            matrix = old.control_matrix(height, width, spec['seed']+controls)
            if (reference_capacity(matrix,source) >= height) != (expected=='sat'):
                raise ValueError('Independent private capacity disagreement')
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
                design='Retain all 753 inherited inputs. Add 36 signed threshold, one-clause repair, overlapping '
                       'and odd-cycle controls. Recheck their labels independently from the raw clauses, and compare '
                       'direct disjoint-pair handling with general bipartite matching.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             private_columns={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
            with patch.object(rule,'private_optimum',side_effect=AssertionError('cold local optimization')), \
                 patch.object(rule,'propose',side_effect=AssertionError('cold proposal')), \
                 patch.object(rule.components,'layout',side_effect=AssertionError('cold layout')), \
                 patch.object(rule.matching,'augment',side_effect=AssertionError('cold matching')):
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
