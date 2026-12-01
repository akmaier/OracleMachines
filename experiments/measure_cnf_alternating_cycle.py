"""Measure shared matching work and verify both branches of a residual cycle."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_alternating_cycle as rule
from experiments import measure_cnf_forced_partners as old

io, packed, rectangles = old.io, old.packed, old.rectangles
PARENT = Path('experiments/results/cnf-forced-partners')
FILES = ('experiments/cnf_alternating_cycle.py', 'experiments/measure_cnf_alternating_cycle.py',
         'solver/test_cnf_alternating_cycle.py')


def cycle_shape(k, kind):
    """Both alternating choices collide until a resource, chord or second cycle is edited."""
    two = kind.startswith('two-')
    width = k + (5 if two else 3)
    a, x, y, z = 2*k, k, k+1, k+2
    holes = [(j,2*i,2*i+1) for i in range(k) for j in range(k)]
    # Only the first forced pair can release a dense resource to the cycle.
    holes.append((x,0,1))
    holes.extend(((x,a,a+1), (0,a+1,a+2), (x,a+2,a+3), (z,a+3,a+4),
                  (y,a+4,a+5), (z,a,a+5)))
    if kind == 'repair-even':
        holes.append((z,a+2,a+3))
    if kind == 'repair-odd':
        holes.append((y,a,a+5))
    if kind.startswith('chord-'):
        holes.append((z if kind == 'chord-repair' else y, a, a+3))
    if two:
        u, v, b = k+3, k+4, a+6
        holes.extend(((u,a+2,a+3), (u,b,b+1), (u,b+1,b+2), (v,b+2,b+3), (v,b,b+3)))
        if kind == 'two-repair':
            holes.append((z,b+1,b+2))
    return width, 2*width, holes


def fresh_panel(seed):
    for k in (4, 8, 12, 16, 20, 24):
        for kind in ('shortage', 'repair-even', 'repair-odd', 'chord-shortage', 'chord-repair',
                     'two-shortage', 'two-repair'):
            width, height, holes = cycle_shape(k, kind)
            group = 'two-cycles' if kind.startswith('two-') else 'chord' if kind.startswith('chord-') else 'single-cycle'
            expected = 'sat' if 'repair' in kind else 'unsat'
            seed += 1
            yield group, f'alternating-{k}-{kind}', rectangles.generated(width, height, holes, seed), expected


def control_matrix(width, seed):
    """Recover the generator's cell labels for the untimed reference only."""
    rng = Random(seed)
    labels = rng.sample(range(10, 1000000), 2 * width * width)
    signed = [v if rng.getrandbits(1) else -v for v in labels]
    return [signed[i:i+width] for i in range(0, len(signed), width)]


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


def trial(source, expected, *, reuse=True):
    meter, tick = packed.Meter(), perf_counter()
    row, proof = dict(verdict='open'), None
    try:
        mode, proof = rule.propose(source, meter, reuse=reuse)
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
    row['augmentations'] = meter.counts['cycle_augmentation']
    row['branches'] = meter.counts['cycle_branch']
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
        if group in ('cycle', 'single-cycle'):
            other, other_proof = trial(source, expected, reuse=False)
            if other['verdict'] != row['verdict'] or other_proof != proof:
                raise ValueError('Rebuilding changed the measured result')
            row['without_reuse'] = other
        rows[name] = row
    io.write(dest/'proofs.json', new)
    io.write(dest/'build.json', dict(cases=rows, seconds=perf_counter()-start, rss_bytes=io.rss(),
                                   new_count=len(new), new_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, spec):
    start = perf_counter()
    rows, new = io.load(dest/'build.json')['cases'], io.load(dest/'proofs.json')
    counts, checked, references = {}, {}, 0
    control_count = 0
    for group, name, source, expected, _, inherited in cases(spec):
        row = rows[name]
        counts.setdefault(group, Counter())[row['verdict']] += 1
        if group in ('single-cycle', 'chord', 'two-cycles'):
            control_count += 1
            width = max(map(len, source))
            matrix = control_matrix(width, spec['seed'] + control_count)
            if old.reference_feasible(source, matrix) != (expected == 'sat'):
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
            if old.reference_feasible(source, proof['matrix']):
                raise ValueError('Independent assignment exists')
            references += 1
    if new:
        raise ValueError('Unused new evidence')
    io.write(dest/'replay.json', dict(cases=checked, counts=counts, reference_refutations=references,
                                      reference_controls=control_count,
                                      seconds=perf_counter()-start, rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    seed = 2026120102
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(fresh_panel(seed))).encode(), mtime=0))
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                parent_protocol=io.binding(PARENT/'protocol.json'), parent_build=io.binding(PARENT/'build.json'),
                parent_proofs=io.binding(PARENT/'proofs.json'), generated_sources=io.binding(panel),
                sources={f: io.sha(f) for f in FILES}, seed=seed, limits=vars(packed.Limits()),
                design='Compare 493 inherited inputs and 42 fresh cycles, resource repairs, chord and coupled-cycle '
                       'controls. Ablate the shared forced matching. Independently enumerate pairings on every '
                       'cycle refutation and on every fresh control including budget stops.')
    io.write(dest/'protocol.json', spec)
    for phase in ('build', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(f) == digest for f, digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json', dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             alternating_cycle={s: io.binding(dest/(s+'.json')) for s in ('protocol', 'build', 'proofs', 'replay')}))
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
                for module, names in ((rule, ('propose', 'solve_cycle', 'saturated_evidence', 'residual_cycle')),
                                      (rule.forced, ('peel', 'sharing_graph')), (rule.components, ('layout', 'components')),
                                      (rule.pairs, ('match_resources',)), (rule.split, ('cover',)),
                                      (rule.forced.previous.frontier, ('optimize', 'evidence')),
                                      (rule.matching, ('augment',)), (rule.forced.previous.prior, ('solve_cell',))):
                    for name in names:
                        stack.enter_context(patch.object(module, name, side_effect=AssertionError('cold discovery')))
                replay(dest, spec)
        else:
            raise ValueError('Unknown phase')
