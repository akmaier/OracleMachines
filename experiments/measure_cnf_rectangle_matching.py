"""Run the matching policy, compare the preceding policy, then cold-check saved proofs."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch
import gzip
import json
import subprocess
import sys

from experiments import cnf_rectangle_matching as rule
from experiments import measure_cnf_signed_proof_transfer as old

io, packed = old.io, old.packed
digest = old.old.ordinary.digest
PARENT = Path('experiments/results/cnf-signed-proof-transfer')
SOURCES = ('experiments/cnf_rectangle_matching.py', 'experiments/measure_cnf_rectangle_matching.py',
           'solver/test_cnf_rectangle_matching.py')


def generated(width, height, holes, seed):
    rng = Random(seed)
    labels = rng.sample(range(10, 1000000), height * width)
    choices = [v if rng.getrandbits(1) else -v for v in labels]
    rows = [choices[i:i+width] for i in range(0,len(choices),width)]
    omitted = {frozenset((-rows[a][c], -rows[b][c])) for c,a,b in holes}
    source = [r.copy() for r in rows]
    for col in zip(*rows):
        for a,b in combinations(col, 2):
            if frozenset((-a,-b)) not in omitted:
                source.append([-a,-b])
    for clause in source:
        rng.shuffle(clause)
    rng.shuffle(source)
    return source


def fresh_shapes():
    # (excess demands, deleted exclusions as column/row/row, expected answer)
    return {
        'parallel': (2, [(0,0,1),(1,0,1)], 'unsat'),
        'star': (2, [(0,0,1),(1,0,2),(2,0,3)], 'unsat'),
        'disjoint': (2, [(0,0,1),(1,2,3)], 'sat'),
        'path': (2, [(0,1,2),(1,0,1),(2,2,3)], 'sat'),
        'odd': (3, [(0,0,1),(1,1,2),(2,2,0),(3,3,4)], 'unsat'),
        'triangle-with-leaves': (3, [(0,0,1),(1,1,2),(2,2,0),(3,0,3),(4,1,4),(5,2,5)], 'sat'),
        'two-in-one-column': (2, [(0,0,1),(0,2,3)], 'unsat'),
        'three-way-sharing': (2, [(0,0,1),(0,0,2),(0,1,2)], 'sat'),
    }


def controls(protocol):
    prior_controls = io.bound(protocol['control_baseline'])['cases']
    for entry in prior_controls:
        h,w = entry['height'],entry['width']
        full, edit, _ = old.generated_control(h, w, entry['seed'])
        source = edit if entry['edited'] else full
        assert digest(source) == entry['source']
        yield ('paired', f'{h}x{w}-' + ('edited' if entry['edited'] else 'full'), source,
               entry['expected'], entry['source-policy'])
    for w in protocol['fresh_widths']:
        for i, (pattern, (excess, holes, expected)) in enumerate(fresh_shapes().items()):
            h = w + excess
            source = generated(w, h, holes, protocol['seed'] + 100*w + i)
            yield 'fresh', f'{h}x{w}-{pattern}', source, expected, None


def cases(protocol):
    older = io.bound(protocol['fixed_baseline'])['cases']
    earlier = io.bound(protocol['fixed_replay'])['additions']
    for name, source, verdict in old.inputs(io.bound(protocol['fixed_protocol'])):
        yield 'fixed', name, source, verdict or earlier[name], older[name]
    panel = protocol['generated_sources']
    if io.sha(panel['path']) != panel['sha256']:
        raise ValueError('Generated panel digest mismatch')
    with gzip.open(panel['path'], 'rt') as stream:
        yield from json.load(stream)


def ledger(meter, tick):
    return dict(work=meter.work, peak=meter.peak, seconds=perf_counter()-tick)


def baseline(source):
    meter = packed.Meter()
    tick = perf_counter()
    verdict = 'open'
    try:
        _, proof, _ = old.route(source, 'source-policy', None, meter)
        if proof is not None:
            verdict = old.verify_payload(source, proof, meter)
    except packed.LimitReached:
        pass
    return dict(verdict=verdict, **ledger(meter, tick))


def build(dest, protocol):
    rows, new = {}, {}
    tick = perf_counter()
    for group, name, source, expected, previous in cases(protocol):
        if previous is None:
            previous = baseline(source)
        meter = packed.Meter()
        record = dict(group=group, source=digest(source), expected=expected,
                      previous=previous.get('verdict','open'), previous_work=previous['work'],
                      previous_peak=previous['peak'])
        if 'seconds' in previous:
            record['previous_seconds'] = previous['seconds']
        rows[name] = record
        if record['previous'] not in ('open', expected):
            raise ValueError(f'Baseline disagreement on {name}')
        start = perf_counter()
        verdict = 'open'
        try:
            mode, proof = rule.propose(source, meter)
            record.update(mode=mode, discovery=ledger(meter, start))
            if proof is not None:
                check_start = perf_counter()
                verdict = rule.check(source, proof, meter)
                record['check_seconds'] = perf_counter()-check_start
                record['check_work'] = meter.work - record['discovery']['work']
        except packed.LimitReached as exc:
            record['stop'] = exc.resource
        record.update(verdict=verdict, total=ledger(meter, start))
        if verdict != 'open':
            if verdict != expected:
                raise ValueError(f'Wrong decision on {name}')
            payload = dict(source=record['source'], evidence=proof)
            if 'certificate' in previous and io.bound(previous['certificate']) == payload:
                record['archived'] = previous['certificate']
            else:
                new[name] = payload
            record['payload_bytes'] = len(io.encode(payload).encode())
    io.write(dest/'proofs.json',new)
    io.write(dest/'build.json',dict(cases=rows, seconds=perf_counter()-tick, rss_bytes=io.rss(),
                                  new_proof_count=len(new), new_file_bytes=(dest/'proofs.json').stat().st_size))


def replay(dest, protocol):
    tick = perf_counter()
    rows = io.load(dest/'build.json')['cases']
    proofs = io.load(dest/'proofs.json')
    counts, records = Counter(), {}
    for group, name, source, expected, _ in cases(protocol):
        row = rows[name]
        if row['verdict'] == 'open':
            if name in proofs or 'archived' in row:
                raise ValueError('Open case has a proof')
            counts[group, 'open'] += 1
            continue
        start = perf_counter()
        payload = io.bound(row['archived']) if 'archived' in row else proofs.pop(name)
        if payload['source'] != digest(source):
            raise ValueError('Source digest mismatch')
        meter = packed.Meter()
        meter.reserve(rule.evidence_words(payload['evidence']))
        verdict = rule.check(source, payload['evidence'], meter)
        if verdict != expected or verdict != row['verdict']:
            raise ValueError('Replay disagreement')
        records[name] = ledger(meter, start)
        counts[group, verdict] += 1
    assert not proofs
    io.write(dest/'replay.json',dict(cases=records, counts={g:{v:counts[g,v] for v in ('sat','unsat','open')}
             for g in ('fixed','paired','fresh')}, seconds=perf_counter()-tick,rss_bytes=io.rss()))


def run(dest):
    dest.mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), parent_manifest=io.binding(PARENT/'manifest.json'),
                fixed_protocol=io.binding(PARENT/'protocol.json'), fixed_baseline=io.binding(PARENT/'source-policy.json'),
                fixed_replay=io.binding(PARENT/'replay.json'), control_baseline=io.binding(PARENT/'controls.json'),
                seed=2026113011, fresh_widths=[6,9,11], depth=rule.DEPTH, limits=vars(packed.Limits()),
                sources={s:io.sha(s) for s in SOURCES}, fresh_shapes=fresh_shapes(),
                design='Baseline from the preceding checkpoint on 171 fixed and 18 paired cases; rerun it '
                       'on all 24 new signed controls. Compare checked source proposals under the same limits. '
                       'Two controls per width leave the proved family. Generator labels are used only for evaluation.')
    panel = dest/'controls.json.gz'
    panel.write_bytes(gzip.compress(io.encode(list(controls(spec))).encode(), mtime=0))
    spec['generated_sources'] = io.binding(panel)
    io.write(dest/'protocol.json', spec)
    for phase in ('build','replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(dest), phase], check=True)
    assert all(io.sha(p)==digest for p,digest in io.bound(spec['parent_manifest'])['artifacts'].items())
    io.write(dest/'checkpoint.json',dict(parent=spec['parent'], source_fingerprints=spec['sources'],
             rectangle_matching={name:io.binding(dest/(name+'.json')) for name in ('protocol','build','proofs','replay')}))
    io.write(dest/'manifest.json',dict(artifacts={str(p):io.sha(p) for p in sorted(dest.iterdir())}))


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(dest)
    else:
        protocol = io.load(dest/'protocol.json')
        assert all(io.sha(p)==digest for p,digest in protocol['sources'].items())
        if sys.argv[2] == 'build':
            build(dest, protocol)
        elif sys.argv[2] == 'replay':
            with patch.object(rule, 'propose', side_effect=AssertionError('cold discovery')), \
                 patch.object(rule, 'layout', side_effect=AssertionError('cold recognition')), \
                 patch.object(rule, 'augment', side_effect=AssertionError('cold matching')), \
                 patch.object(rule.prior, 'solve_cell', side_effect=AssertionError('cold search')), \
                 patch.object(old, 'generated_control', side_effect=AssertionError('cold generator')):
                replay(dest, protocol)
        else:
            raise ValueError('Unknown phase')
