"""Measure assignment and Hall-witness reuse while rotating a singleton around an odd cycle."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_singleton_cycle as rule
from experiments import measure_cnf_singleton_paths as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-singleton-paths')
FILES = ('experiments/cnf_singleton_cycle.py', 'experiments/measure_cnf_singleton_cycle.py',
         'solver/test_cnf_singleton_cycle.py')


def cycle_shape(k, half, kind):
    """Three consecutive contested cycle edges, or a common pool for all cycle pairs."""
    width = k + half + 1
    height = 2*width-1
    offset = 2*k
    size = 2*half+1
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    if kind.startswith('pool'):
        # The final forced pair can use both spare resources. Every column permits
        # sharing, while the other fixed pairs still compete with the cycle.
        holes = [(j,2*i,2*i+1) for i in range(k-1) for j in range(k-1)]
        holes.extend((j,2*k-2,2*k-1) for j in (k-1,k+half-1,k+half))
    for i in range(size):
        a,b = sorted((offset+i, offset+(i+1)%size))
        if kind.startswith('pool'):
            columns = list(range(k,k+half-1))
            if i == 0:
                columns.append(0)
            if kind == 'pool-repair' and i == half:
                columns.append(k+half-1)
        elif i < 3:
            columns = [0]
            if kind == 'repair' and i == 2:
                columns.append(k+1)
        else:
            columns = [k+i//2]
        holes.extend((j,a,b) for j in columns)
    if kind == 'chord-repair':
        holes.append((k,offset+1,offset+5))
    if kind == 'chord-conflict':
        holes.append((k,offset+3,offset+6))
    return width,height,holes


def fresh_panel(seed):
    for k,half in ((4,4),(8,5),(12,6),(16,7),(20,8)):
        for kind in ('conflict','repair','pool','pool-repair','chord-conflict','chord-repair'):
            width,height,holes = cycle_shape(k,half,kind)
            seed += 1
            yield ('rotation-'+kind, f'rotation-{k}-{half}-{kind}',
                   rectangles.generated(width,height,holes,seed),
                   'unsat' if kind in ('conflict','pool','chord-conflict') else 'sat')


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


def trial(source, expected, *, reuse=True, skip=True, pool_bound=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse, skip=skip, pool_bound=pool_bound)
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
    row.update(candidates=meter.counts['cycle_candidate'], retained=meter.counts['retained_cycle_matches'],
               augmentations=meter.counts['partner_augmentation'])
    if isinstance(proof, dict) and proof.get('format') == rule.FORMAT:
        row.update(eligible=len(proof['cycle']), halls=len(proof.get('halls',())),
                   pool_pairs=len(proof['pool_pairs']) if 'pool_pairs' in proof else None)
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
        if group in ('singleton-odd-cycle','rotation-conflict','rotation-repair','rotation-pool','rotation-pool-repair'):
            row['rotation_only'], _ = trial(source, expected, pool_bound=False)
            row['without_reuse'], _ = trial(source, expected, reuse=False, pool_bound=False)
            row['without_skips'], _ = trial(source, expected, skip=False, pool_bound=False)
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked = {}, {}
    controls = references = 0
    for group, name, source, expected, before, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if before is None:
            controls += 1
            width = max(map(len, source))
            matrix = old.control_matrix(2*width-1, width, spec['seed']+controls)
            feasible = old.reference_feasible(source,matrix)
            if feasible != (expected == 'sat'):
                raise ValueError('Independent control label disagreement')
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
            if old.reference_feasible(source, proof['matrix']):
                raise ValueError('Independent singleton pairing exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=controls, seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120106
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare 638 inherited sources and 30 fresh cycle shortages, single-permission repairs and chords. '
                       'Independently verify all fresh labels, including open cases. Measure match reuse and skipping '
                       'positions covered by a Hall witness, including wraparound. Compare a common resource bound with rotation alone.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             singleton_cycle={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose','solve_cycle','singleton_evidence','paths_and_cycle','covered_rotations','pool_shortage')),
                                      (rule.tree, ('search','augment')), (rule.forced, ('peel','sharing_graph')),
                                      (rule.previous, ('propose','solve_paths')), (rule.components, ('layout','components')),
                                      (rule.pairs, ('match_resources',)), (rule.matching, ('augment',)),
                                      (rule.forced.previous.frontier, ('optimize','evidence'))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
