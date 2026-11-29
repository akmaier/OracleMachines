"""Run the retained-storage experiment from the repository root.

python3 -m experiments.measure_cnf_storage_separator OUTPUT_DIRECTORY
"""
import gzip
import hashlib
import json
import random
import subprocess
import sys
import time
from collections import Counter
from itertools import product
from pathlib import Path
from unittest.mock import patch

from experiments import compare_cnf_lazy_separator as parent
from experiments import cnf_storage_separator as method

PARENT = Path('experiments/results/cnf-lazy-separator')
FILES = [Path(__file__).relative_to(Path.cwd()), Path('experiments/cnf_storage_separator.py'),
         Path('solver/test_cnf_storage_separator.py')]
SEED = 2026112922


def panel():
    rows = list(parent.load(PARENT / 'panel.json'))
    targets = parent.load(PARENT / 'remaining-admissions.json')['recent_union_summary']['storage_only_clause_admission_ids']
    rng = random.Random(SEED)
    for row in list(rows):
        if row['id'] in targets:
            source = row['source']
            variables = sorted({abs(v) for c in source for v in c})
            mapping = dict(zip(variables, rng.sample(range(10000, 90000), len(variables))))
            for v in variables:
                mapping[v] *= rng.choice((-1, 1))
            edited = [[mapping[abs(v)] * (1 if v > 0 else -1) for v in c] for c in source]
            for c in edited:
                rng.shuffle(c)
            rng.shuffle(edited)
            rows.append(dict(id='renamed-' + row['id'], group='paired-renaming', source=edited))
    return rows


def worker(out, arm, repeat):
    protocol = parent.load(out / 'protocol.json')
    for path, expected in protocol['sources'].items():
        assert parent.sha(path) == expected
    historical = {c['id']: c for c in parent.load(PARENT / 'lazy-0/report.json')['cases']}
    method_fn = method.discover if arm == 'storage' else method.lazy.discover
    cases = []
    for row in panel():
        start = time.perf_counter()
        counts = Counter()
        proof, diag = method_fn(row['source'], counts)
        discovery = time.perf_counter() - start
        start = time.perf_counter()
        result = parent.check(row['source'], proof, 'lazy', Counter())
        checking = time.perf_counter() - start
        start = time.perf_counter()
        raw = parent.encode(proof).encode()
        packed = gzip.compress(raw, mtime=0)
        digest = hashlib.sha256(packed).hexdigest()
        old = historical.get(row['id'])
        if old and old['certificate']['sha256'] == digest:
            certificate = old['certificate']
        else:
            path = out / (digest + '.json.gz')
            if not path.exists():
                path.write_bytes(packed)
            certificate = parent.binding(path)
        persistence = time.perf_counter() - start
        cases.append(dict(id=row['id'], certificate=certificate, result=result, diag=diag, counts=counts,
                          json_bytes=len(raw), gzip_bytes=len(packed), discovery=discovery,
                          checking=checking, persistence=persistence))
    parent.write(out / f'{arm}-{repeat}.json', dict(cases=cases, rss=parent.rss()))


def replay(out):
    cases = parent.load(out / 'storage-0.json')['cases']
    start = time.perf_counter()
    with patch.object(method, 'bounded_project', side_effect=AssertionError), \
         patch.object(method, 'discover', side_effect=AssertionError), \
         patch.object(method.lazy, 'discover', side_effect=AssertionError):
        for row, case in zip(panel(), cases, strict=True):
            assert row['id'] == case['id']
            proof = parent.read_certificate(case['certificate'])
            result = parent.check(row['source'], proof, 'lazy', Counter())
            # Persisted JSON models have string keys for integer variable names.
            assert json.loads(parent.encode(result)) == case['result'], row['id']
    parent.write(out / 'replay.json', dict(cases=len(cases), seconds=time.perf_counter() - start,
                                           peak_rss=parent.rss(), constructors_disabled=True))


def exhaustive():
    counts = Counter()
    clauses = [[i * s for i, s in enumerate(signs, 1) if s] for signs in product((-1, 0, 1), repeat=2)]
    for mask in range(1 << len(clauses)):
        source = [c for i, c in enumerate(clauses) if mask & (1 << i)]
        truth = any(all(any(values[abs(v)-1] == (v > 0) for v in c) for c in source)
                    for values in product((False, True), repeat=2))
        for cap in (0, 1, 2, 4, 8):
            limits = dict(state_limit=0, message_limit=cap)
            proof, diag = method.discover(source, **limits)
            old, od = method.lazy.discover(source, **limits)
            result = method.mixed.check(source, proof)
            assert proof['order'] == old['order'] and proof['messages'][:len(old['messages'])] == old['messages']
            if result['answer'] is not None:
                assert result['answer'] == truth
            for attempt in diag['attempts']:
                counts['accepted' if attempt['accepted'] else 'overflow'] += 1
                assert attempt['held_units'] <= attempt['available']
            if result['answer'] is not None and od['reason'] == 'representation-limit':
                counts['new_decisions'] += 1
            counts['comparisons'] += 1
    assert counts['accepted'] and counts['overflow'] and counts['new_decisions']
    return counts


def analyze(out, times):
    rows = panel()
    summary = dict(arms={}, progress=[], exhaustive=exhaustive())
    baseline = parent.load(out / 'lazy-0.json')['cases']
    storage = parent.load(out / 'storage-0.json')['cases']
    for arm in ('lazy', 'storage'):
        runs = [parent.load(out / f'{arm}-{i}.json') for i in range(2)]
        cases = runs[0]['cases']
        for a, b in zip(cases, runs[1]['cases'], strict=True):
            for key in ('id', 'certificate', 'result', 'diag', 'counts', 'json_bytes', 'gzip_bytes'):
                assert a[key] == b[key]
        summary['arms'][arm] = dict(
            seconds={k:sum(sum(c[k] for c in r['cases']) for r in runs)/2
                     for k in ('discovery', 'checking', 'persistence')},
            coverage=Counter(str(c['result']['answer']) for c in cases),
            bytes=sum(c['gzip_bytes'] for c in cases), rss=max(r['rss'] for r in runs),
            worker_process_seconds=times[arm])
    old_cases = parent.load(PARENT / 'lazy-0/report.json')['cases']
    for old, new in zip(old_cases, baseline[:len(old_cases)], strict=True):
        for k in ('id', 'result', 'certificate', 'counts'):
            assert old[k] == new[k]
        assert old['diagnostic'] == new['diag']
    for row, a, b in zip(rows, baseline, storage, strict=True):
        assert row['id'] == a['id'] == b['id']
        before = parent.read_certificate(a['certificate'])
        after = parent.read_certificate(b['certificate'])
        if before is None:
            assert after is None
            continue
        count = len(before['messages'])
        assert before['order'] == after['order'] and before['messages'] == after['messages'][:count]
        if a['result']['answer'] is not None:
            assert a['certificate'] == b['certificate'] and a['result'] == b['result']
        if b['diag']['attempts']:
            summary['progress'].append(dict(id=b['id'], before=count, after=b['diag']['completed'],
                                            reason=b['diag']['reason'], attempts=b['diag']['attempts'],
                                            stop=b['diag']['stop'], answer=b['result']['answer']))
        else:
            assert a['certificate'] == b['certificate']
    # Diagnostic only: fully materialize the first rejected proposal on the nine
    # predeclared targets. This is separate from the bounded worker timings.
    targets = parent.load(PARENT / 'remaining-admissions.json')['recent_union_summary']['storage_only_clause_admission_ids']
    audit = []
    for row, a, b in zip(rows, baseline, storage, strict=True):
        if row['id'] not in targets:
            continue
        proof = parent.read_certificate(a['certificate'])
        clauses, graph = method.boolean.layout(row['source'], Counter())
        order = proof['order']
        seps, children, buckets = method.boolean.prepare(clauses, graph, order, Counter())
        i = len(proof['messages'])
        active, debit = method.mixed.cnf_inputs(i, buckets, children, seps, proof['messages'], Counter())
        parts, pairs, bound, work = method.mixed.estimates(active, order[i], Counter())
        counts = Counter()
        complete = method.clause.project(parts, counts)
        actual = sum(1 + len(c) for c in complete)
        first = b['diag']['attempts'][0]
        assert (pairs, bound, work) == (first['pairs'], first['bound'], first['work'])
        assert first['accepted'] == (actual <= first['available'])
        if first['accepted']:
            checked = parent.read_certificate(b['certificate'])['messages'][i]
            assert checked == dict(kind='clause', data=[list(c) for c in complete])
        else:
            assert first['available'] < first['overflow_units'] <= actual
        audit.append(dict(id=row['id'], pivot=order[i], available=first['available'], bound=bound,
                          actual=actual, clauses=len(complete), accepted=first['accepted'],
                          full_pairs=counts['clause_resolution_pairs'], visited_pairs=first['pairs_visited']))
    assert len(audit) == 9
    summary['first_target_outputs'] = audit
    parent.write(out / 'analysis.json', summary)


def run(out):
    out.mkdir()
    parent.write(out / 'protocol.json', dict(
        parent=parent.binding(PARENT / 'checkpoint.json'), parent_manifest=parent.binding(PARENT / 'manifest.json'),
        panel=parent.binding(PARENT / 'panel.json'), targets=parent.binding(PARENT / 'remaining-admissions.json'),
        seed=SEED, sources={str(f):parent.sha(f) for f in FILES},
        scope='All 158 previous inputs plus one signed renaming per each of nine exposed targets. '
              'The nine derived controls share source structure. Both arms use the lazy default caps.'))
    times = dict(lazy=[], storage=[])
    for i, arms in enumerate((('lazy','storage'), ('storage','lazy'))):
        for arm in arms:
            start = time.perf_counter()
            subprocess.run([sys.executable, '-m', __spec__.name, str(out), 'worker', arm, str(i)], check=True)
            times[arm].append(time.perf_counter() - start)
    subprocess.run([sys.executable, '-m', __spec__.name, str(out), 'replay'], check=True)
    analyze(out, times)
    protocol = parent.load(out / 'protocol.json')
    cp = parent.bound(protocol['parent'])
    for f, h in cp['source_fingerprints'].items():
        assert parent.sha(f) == h
    for f, h in parent.bound(protocol['parent_manifest'])['artifacts'].items():
        assert parent.sha(f) == h
    cp.update(parent_checkpoint=protocol['parent'],
              source_fingerprints={**cp['source_fingerprints'], **protocol['sources']},
              storage_separator={n:parent.binding(out / (n+'.json')) for n in ('protocol','analysis','replay')})
    parent.write(out / 'checkpoint.json', cp)
    parent.write(out / 'manifest.json', dict(artifacts={str(f):parent.sha(f) for f in sorted(out.iterdir())}))


if __name__ == '__main__':
    output = Path(sys.argv[1])
    if len(sys.argv) == 2:
        run(output)
    elif sys.argv[2] == 'worker':
        worker(output, sys.argv[3], int(sys.argv[4]))
    elif sys.argv[2] == 'replay':
        replay(output)
