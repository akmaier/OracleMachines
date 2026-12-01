"""Measure checked partner branching on chorded, independent and coupled demand cycles."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_partner_search as rule
from experiments import measure_cnf_alternating_cycle as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-alternating-cycle')
FILES = ('experiments/cnf_partner_search.py', 'experiments/measure_cnf_partner_search.py',
         'solver/test_cnf_partner_search.py')


def cycle_ring(k, n, coupled, repaired):
    """Each four-cycle selects a first and a second pair. Couple only the second resources."""
    width = k + 2*n
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    holes.extend(((k,0,1), (0,2*k,2*k+1)))
    for i in range(n):
        a, p, q = 2*k+4*i, k+i, k+n+i
        if not coupled and i == n-1:
            # Both orientations collide, even though both resources permit sharing.
            holes.extend(((p,a,a+1), (p,a+2,a+3), (q,a+1,a+2), (q,a,a+3)))
            if repaired:
                holes.append((q,a+2,a+3))
            continue
        alternate = k+n+(i+1)%n if coupled else q
        if coupled and not repaired:
            if q == width-1:
                q = width-2
            if alternate == width-1:
                alternate = width-2
        holes.extend(((p,a,a+1), (p,a+1,a+2), (q,a+2,a+3), (alternate,a,a+3)))
    if coupled:
        holes.append((width-1,2*k,2*k+1))
    return width, 2*width, holes


def pooled_cycles(k, n, repaired):
    """The last demand of each cycle always needs one of the same n-1 resources."""
    width = k + 2*n
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    holes.extend(((k,0,1), (0,2*k,2*k+1), (width-1,2*k,2*k+1)))
    for i in range(n):
        a, p = 2*k+4*i, k+i
        holes.extend(((p,a,a+1), (p,a+1,a+2)))
        for j in range(k+n, width-1):
            holes.extend(((j,a+2,a+3), (j,a,a+3)))
        if repaired and i == n-1:
            holes.append((width-1,a+2,a+3))
    return width, 2*width, holes


def fresh_panel(seed):
    for k,n in ((4,2), (4,3), (4,4), (4,6), (4,8), (4,10), (8,8)):
        for coupled in (False, True):
            for repaired in (False, True):
                group = 'cycle-ring' if coupled else 'independent-cycles'
                name = f'{group}-{k}-{n}-' + ('repaired' if repaired else 'shortage')
                width,height,holes = cycle_ring(k,n,coupled,repaired)
                seed += 1
                yield group, name, rectangles.generated(width,height,holes,seed), 'sat' if repaired else 'unsat'
    for n in (4,6,8,10):
        for repaired in (False, True):
            width,height,holes = pooled_cycles(4,n,repaired)
            name = f'pool-4-{n}-' + ('repaired' if repaired else 'shortage')
            seed += 1
            yield 'pool', name, rectangles.generated(width,height,holes,seed), 'sat' if repaired else 'unsat'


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


def trial(source, expected, *, reuse=True, factor=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse, factor=factor)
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
    row.update(augmentations=meter.counts['partner_augmentation'], splits=meter.counts['partner_split'],
               nodes=meter.counts['partner_tree_node'], hall_leaves=meter.counts['partner_hall_leaf'],
               writes=meter.counts['partner_owner_write']//4, restores=meter.counts['partner_owner_restore']//4,
               rebuild_words=meter.counts['rebuild_partner_seed'])
    row['frontier_transitions'] = meter.counts['frontier_transition']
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
        if group in ('chord', 'two-cycles', 'cycle-ring', 'pool'):
            other, other_proof = trial(source, expected, reuse=False)
            if other_proof is not None and proof is not None and other_proof != proof:
                raise ValueError('Rebuilding changed the measured result')
            row['without_reuse'] = other
        if group == 'independent-cycles':
            row['without_factoring'], _ = trial(source, expected, factor=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def pool_projection(source, matrix):
    """Inspect the known control rows separately from measured source-only discovery."""
    n = (len(matrix[0])-4)//2
    distinguished = [8+4*i+3 for i in range(n)]
    clauses = {tuple(sorted(c)) for c in source}
    support = set()
    for a in distinguished:
        for j,lit in enumerate(matrix[a]):
            for b,demand in enumerate(matrix):
                if a != b and tuple(sorted((-lit,-demand[j]))) not in clauses:
                    if b in distinguished:
                        raise ValueError('Distinguished demands can share a resource')
                    support.add(j)
    return dict(demands=distinguished, shared_resources=sorted(support))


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
            matrix = old.control_matrix(width, spec['seed'] + control_count)
            if old.old.reference_feasible(source, matrix) != (expected == 'sat'):
                raise ValueError('Control label disagrees with independent pairing search')
            if group == 'pool':
                projections[name] = pool_projection(source, matrix)
                projection = projections[name]
                expected_size = len(projection['demands']) - (expected == 'unsat')
                if len(projection['shared_resources']) != expected_size:
                    raise ValueError('Pooled control resource count changed')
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
            if old.old.reference_feasible(source, proof['matrix']):
                raise ValueError('Independent assignment exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=control_count, pool_projections=projections,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120103
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare 535 inherited inputs and 36 fresh controls with two to ten independent or '
                       'coupled demand cycles. Compare rollback with rebuilding at split nodes and compare '
                       'factoring with joint search. Independently check all new control labels and tree deficits.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             partner_search={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'search', 'augment', 'rollback', 'saturated_evidence')),
                                      (rule.previous, ('residual_cycle', 'solve_cycle')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.components, ('layout','components')), (rule.pairs, ('match_resources',)),
                                      (rule.forced.previous.frontier, ('optimize','evidence')), (rule.matching, ('augment',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
