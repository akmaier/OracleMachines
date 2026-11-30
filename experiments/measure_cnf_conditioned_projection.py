"""Run python3 -m experiments.measure_cnf_conditioned_projection NEW_DIRECTORY."""
from collections import Counter
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import gzip
import json
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from experiments import cnf_conditioned_projection as method
from experiments import measure_cnf_local_order as prior
from solver.test_cnf_conditioned_projection import audit

io = prior.io
PARENT = Path('experiments/results/cnf-local-order-storage')
LOCAL = Path('experiments/results/cnf-local-order')
FILES = ['experiments/cnf_conditioned_projection.py', 'experiments/measure_cnf_conditioned_projection.py',
         'solver/test_cnf_conditioned_projection.py']


def prepare(seed):
    if seed is None:
        return None, 'no-order'
    prefix = seed['prefix']
    cut = max(0, len(prefix['messages']) - prior.local.REWIND)
    kept = dict(prefix, messages=prefix['messages'][:cut])
    if any(m['kind'] != 'clause' for m in kept['messages']):
        return None, 'retained-table'
    return kept, None


def store(out, proof):
    if proof is None:
        return None
    refs = []
    for step in proof['steps']:
        data = gzip.compress(io.encode(step).encode(), mtime=0)
        key = sha256(data).hexdigest()
        path = out/'steps'/(key+'.gz')
        if path.exists():
            assert path.read_bytes() == data
        else:
            path.write_bytes(data)
        refs.append(key)
    return dict(selector=proof['selector'], steps=refs)


def read(out, ref):
    if ref is None:
        return None
    steps = [io.read_certificate(dict(path=str(out/'steps'/(key+'.gz')), sha256=key)) for key in ref['steps']]
    return dict(format=method.FORMAT, selector=ref['selector'], steps=steps)


def attempts(out, name, source, prefix, plans):
    rows = []
    for kind, arm, plan in plans:
        start = perf_counter()
        proof, diag = method.build(source, prefix, plan, split=arm=='split')
        acquired = perf_counter() - start
        start = perf_counter()
        ref = store(out, proof)
        rows.append(dict(id=name, group=kind, arm=arm, plan=plan, proof=ref, diag=diag,
                         acquire=acquired, persist=perf_counter()-start))
    return rows


def worker(out, spec, phase):
    start = perf_counter()
    rows = []
    excluded = {}
    for name, source, record in prior.panel(io.bound(spec['old_protocol'])):
        if record['verdict']['answer'] is not None or (phase == 'target' and name != 'e009'):
            continue
        prefix, reason = prepare(prior.load_seed(record))
        if prefix is None:
            excluded[name] = reason
            continue
        tail = prefix['order'][len(prefix['messages']):]
        if phase == 'target':
            assert len(tail) >= 12
            plans = [('permutation', arm, list(order)+tail[4:5]) for order in permutations(tail[:4])
                     for arm in ('plain', 'split')]
            plans += [('downstream', 'split', tail[:4]+[v]) for v in tail[4:12]]
        else:
            plans = [('panel', phase, tail[:5])]
        rows.extend(attempts(out, name, source, prefix, plans))
    io.write(out/(phase+'.json'), dict(attempts=rows, excluded=excluded,
                                       seconds=perf_counter()-start, rss=io.rss()))


def replay(out, spec):
    start = perf_counter()
    by_name = {}
    for phase in ('plain', 'split', 'target'):
        for row in io.load(out/(phase+'.json'))['attempts']:
            by_name.setdefault(row['id'], []).append(row)
    results = Counter()
    checked = []
    groups = Counter()
    with patch.object(method, 'build', side_effect=AssertionError), \
         patch.object(method, 'specialize', side_effect=AssertionError), \
         patch.object(method, 'step', side_effect=AssertionError), \
         patch.object(method.local, 'initial_frontier', side_effect=AssertionError):
        for name, source, old in prior.panel(io.bound(spec['old_protocol'])):
            seed = prior.load_seed(old)
            incumbent = prior.seed_result(source, seed)
            assert json.loads(io.encode(incumbent)) == old['verdict']
            answer = incumbent['answer']
            prefix, _ = prepare(seed)
            for row in by_name.pop(name, []):
                proof = read(out, row['proof'])
                if proof is None:
                    assert row['diag']['completed'] == 0
                    continue
                t = perf_counter()
                verdict, branches = method.check(source, prefix, proof)
                seconds = perf_counter() - t
                completed = ([proof['selector']] if proof['selector'] is not None else []) + [
                    s['pivot'] for s in proof['steps']]
                assert completed == row['plan'][:row['diag']['completed']]
                assert (proof['selector'] is None) == (row['arm'] == 'plain')
                intersection = branches[0] & branches[1]
                merged = branches[0] | branches[1]
                units = sum(1+len(c)+int(row['arm']=='split') for c in merged)
                assert units == row['diag']['residual_units'] and len(intersection) == row['diag']['common_rows']
                if verdict['answer'] is not None:
                    assert answer is None or answer is verdict['answer']
                    answer = verdict['answer']
                checked.append(dict(id=name, group=row['group'], arm=row['arm'], plan=row['plan'],
                                    completed=completed, answer=verdict['answer'],
                                    branch_rows=list(map(len, branches)), shared_rows=len(intersection),
                                    seconds=seconds))
                groups[row['group']] += 1
            results[str(answer)] += 1
    assert not by_name
    io.write(out/'replay.json', dict(answers=results, groups=groups, checked=checked,
                                     seconds=perf_counter()-start, rss=io.rss()))


def summary(out):
    result = dict(truth_audit=audit(), arms={})
    for phase in ('plain', 'split', 'target'):
        section = io.load(out/(phase+'.json'))
        rows = section['attempts']
        keys = {k for r in rows if r['proof'] for k in r['proof']['steps']}
        result['arms'][phase] = dict(attempts=len(rows), excluded=Counter(section['excluded'].values()),
                completed=Counter(r['diag']['completed'] for r in rows),
                work=sum(r['diag']['work'] for r in rows), seconds=section['seconds'], rss=section['rss'],
                acquisition=sum(r['acquire'] for r in rows), persistence=sum(r['persist'] for r in rows),
                gzip_bytes=sum((out/'steps'/(k+'.gz')).stat().st_size for k in keys))
    return result


def run(out):
    out.mkdir()
    (out/'steps').mkdir()
    spec = dict(parent=io.binding(PARENT/'checkpoint.json'), old_protocol=io.binding(LOCAL/'protocol.json'),
                manifests=[io.binding(p/'manifest.json') for p in (PARENT, LOCAL)],
                sources={f:io.sha(f) for f in FILES}, pair_limit=method.base.lazy.PAIR_LIMIT,
                work_limit=method.base.lazy.WORK_LIMIT, storage_limit=method.base.lazy.MESSAGE_LIMIT,
                design='Compare literal-owned resolution with and without one selector, sharing neutral rows in both. On every eligible unresolved input, retry the original next five pivots after the same rollback. On exposed e009 enumerate four selector choices times six residual orders against all 24 unsplit orders with pivot 7 next. Separately probe the next eight original pivots after the natural split block. Each trial pays for its prefix and setup anew.')
    io.write(out/'protocol.json', spec)
    for phase in ('plain', 'split', 'target', 'replay'):
        subprocess.run([sys.executable, '-m', __spec__.name, str(out), phase], check=True)
    io.write(out/'analysis.json', summary(out))
    cp = io.bound(spec['parent'])
    for ref in spec['manifests']:
        assert all(io.sha(f) == h for f,h in io.bound(ref)['artifacts'].items())
    cp['source_fingerprints'].update(spec['sources'])
    assert all(io.sha(f) == h for f,h in cp['source_fingerprints'].items())
    cp.update(parent_checkpoint=spec['parent'], conditioned_projection={
        k:io.binding(out/(k+'.json')) for k in ('protocol','analysis','plain','split','target','replay')})
    io.write(out/'checkpoint.json', cp)
    io.write(out/'manifest.json', dict(artifacts={str(f):io.sha(f) for f in sorted(out.rglob('*')) if f.is_file()}))


if __name__ == '__main__':
    output = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(output)
    else:
        protocol = io.load(output/'protocol.json')
        assert all(io.sha(f) == h for f,h in protocol['sources'].items())
        phase = sys.argv[2]
        if phase == 'replay':
            replay(output, protocol)
        elif phase in ('plain', 'split', 'target'):
            worker(output, protocol, phase)
        else:
            raise ValueError(phase)
