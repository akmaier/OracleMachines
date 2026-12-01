"""Measure checked shortages shared across all choices of demand partners."""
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

from experiments import cnf_demand_resource_hall as rule
from experiments import measure_cnf_partner_search as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-partner-search')
FILES = ('experiments/cnf_demand_resource_hall.py', 'experiments/measure_cnf_demand_resource_hall.py',
         'solver/test_cnf_demand_resource_hall.py')


def overlap_shape(k, n, kind):
    """Give each distinguished row a different subset of a common pool."""
    width,height,holes = old.pooled_cycles(k,n,False)
    first, limit = k+n, width-1
    kept = []
    for j,a,b in holes:
        if first <= j < limit and b >= 2*k and (b-2*k)%4 == 3:
            i = (b-2*k)//4
            if (i < n-1 and j-first == i) or (i == n-1 and j-first in (0,n-2)):
                continue
        kept.append((j,a,b))
    if kind == 'resource-repair':
        kept.append((limit,height-2,height-1))
    if kind in ('one-crossing','two-crossings'):
        kept.append((first+2,2*k+3,2*k+7))
    if kind == 'two-crossings':
        kept.append((limit,2*k+2,2*k+6))
    return width,height,kept


RENAMING_SEED = 270100


def fresh_panel(seed):
    for n in (4,6,8,10,12):
        for kind in ('shortage','resource-repair','one-crossing','two-crossings'):
            width,height,holes = overlap_shape(4,n,kind)
            name = f'overlap-pool-{n}-{kind}'
            group = 'cross-pool' if kind in ('one-crossing','two-crossings') else 'unequal-pool'
            seed += 1
            yield group, name, rectangles.generated(width,height,holes,seed), (
                'sat' if kind in ('resource-repair','two-crossings') else 'unsat')
    width, height, holes = overlap_shape(4, 10, 'one-crossing')
    for label_seed in range(RENAMING_SEED, RENAMING_SEED + 12):
        yield ('renamed-cross', f'renamed-cross-{label_seed}',
               rectangles.generated(width, height, holes, label_seed), 'unsat')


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


def trial(source, expected, *, equal_only=False):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, equal_only=equal_only)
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
    row.update(equal=meter.counts['equal_domain_shortage'], mixed=meter.counts['mixed_domain_shortage'],
               projection_searches=meter.counts['projected_augmentation'], splits=meter.counts['partner_split'],
               tried_bipartition=bool(meter.counts['bipartition_row']),
               hall_leaves=meter.counts['partner_hall_leaf']-meter.counts['mixed_domain_shortage'])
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
        if group in ('pool','unequal-pool','cross-pool','cycle-ring'):
            row['equal_domains_only'], _ = trial(source, expected, equal_only=True)
        if group == 'renamed-cross':
            with patch.object(rule, 'bipartition', return_value=[]):
                row['greedy_only'], _ = trial(source, expected)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def reference_projection(source, matrix, selected):
    canonical = {tuple(sorted(set(clause))) for clause in source}
    if any(tuple(sorted(row)) not in canonical for row in matrix):
        raise ValueError('Reference demand binding failed')
    chosen = set(selected)
    support = {i:set() for i in selected}
    for j in range(len(matrix[0])):
        neighbors = [set() for _ in matrix]
        for a,b in combinations(range(len(matrix)), 2):
            if tuple(sorted((-matrix[a][j],-matrix[b][j]))) in canonical:
                continue
            if neighbors[a] & neighbors[b] or (a in chosen and b in chosen):
                raise ValueError('Reference occupancy or independence check failed')
            neighbors[a].add(b)
            neighbors[b].add(a)
            if a in chosen:
                support[a].add(j)
            if b in chosen:
                support[b].add(j)
    union = set().union(*support.values())
    if len(union) >= len(chosen):
        raise ValueError('Reference resource count failed')
    return dict(rows=len(chosen), resources=len(union),
                distinct_domains=len({frozenset(s) for s in support.values()}))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked, references = {}, {}, 0
    control_count = 0
    projections = {}
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            control_count += 1
            width = max(map(len, source))
            seed = int(name.rsplit('-', 1)[1]) if group == 'renamed-cross' else spec['seed'] + control_count
            matrix = old.old.control_matrix(width, seed)
            if old.old.old.reference_feasible(source, matrix) != (expected == 'sat'):
                raise ValueError('Control label disagrees with independent pairing search')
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
            projections[name] = reference_projection(source, proof['matrix'], proof['rows'])
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=control_count, checked_projections=projections,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120104
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, renaming_seed=RENAMING_SEED, limits=vars(packed.Limits()),
                design='Compare 571 inherited inputs and 20 fresh unequal-domain and crossing controls plus 12 signed relabelings of the ten-cycle crossing. '
                       'Compare greedy coloring alone on the relabelings. Compare equal-domain discovery with matching incompatible demand rows. Independently '
                       'verify each projected shortage and every fresh control label including budget stops.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             demand_resource_hall={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose','projected_rows','independent_classes','bipartition','match_classes','saturated_evidence')),
                                      (rule.previous, ('augment','search','rollback')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.components, ('layout','components')), (rule.pairs, ('match_resources',)),
                                      (rule.forced.previous.frontier, ('optimize','evidence')), (rule.matching, ('augment',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
