"""Reconcile D21's deposited receipts. Optionally compare an isolated replay tree."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / 'experiments/results'


def read(name, base=R):
    paths = list(base.glob(name))
    assert len(paths) == 1, name
    return json.loads(paths[0].read_bytes())


def rows_by(items, key):
    rows = {key(r): r for r in items}
    assert len(rows) == len(items)
    return rows


def count_sources():
    missing = read('cnf-opus-dec21-review/replayed.json')
    deposit = read('d21-01-*/manifest.json')
    assert set(missing['missing']) == {o['sha256'] for o in deposit['objects']}
    index = read('d20-05-replay-index/index.json')['units']
    rows = read('d21-02-*/run.json')['rows']
    key = lambda r: (r['run'], r['tag'])
    accepted = rows_by(rows, key)
    assert len(rows) == 90 and accepted.keys() == rows_by(index, key).keys()
    inputs, successes, files, receipts = {}, set(), set(), Counter()
    for u in index:
        row = accepted[key(u)]
        assert row['accepted'] and row['witness'] == u['witness']
        roles = {k: v['sha256'] for k, v in u['files'].items()}
        if u['source_tracked']:
            roles['cnf'] = u['source_tracked']['sha256']
        files.add(tuple(sorted(roles.items())))
        digest = roles['cnf']
        verdict = {'model.json': 'SAT', 'cert.json': 'UNSAT'}[u['witness']]
        assert inputs.setdefault(digest, verdict) == verdict
        if row['recorded_success']:
            successes.add(digest)
            receipts[verdict] += 1
    assert len(files) == 30 and sum(receipts.values()) == 81 and len(inputs) == 19
    sample = read('d21-06-*/run.json')
    assert len(rows_by(sample['rows'], lambda r: r['original_sha256'])) == 200
    assert [r['id'] for r in sample['rows'] if r['status'] != 'agrees'] == ['02780']
    originals = {}
    for r in sample['rows']:
        if r['status'] == 'agrees':
            assert r['checker_accepts'] and r['truth'] is r['recorded_answer']
            verdict = 'SAT' if r['truth'] else 'UNSAT'
            h = r['original_sha256']
            assert inputs.get(h, verdict) == verdict
            originals[h] = verdict
    assert len(originals) == 199 and not originals.keys() & inputs.keys()
    return dict(indexed_entries=len(rows), successful_entries=receipts, timeout_artifacts=len(rows)-sum(receipts.values()),
                file_sets=len(files), sources=Counter(inputs.values()), sources_with_success=Counter(inputs[h] for h in successes),
                sample=Counter(originals.values()), missing_sample='02780',
                common_source_hashes=len(originals.keys() & inputs.keys()))


def timing():
    log = read('d21-04-*/run.json')
    baseline = log['control']['rows']
    assert len(baseline) == 12
    ratio = max(round(r['recorded']/r['now'], 3) for r in baseline)
    assert ratio == 1.511
    before = rows_by(read('k20-22-replay-cpu/run.json')['y2018']['rows'], lambda r: r['id'])
    repeat = rows_by(log['y2018']['rows'], lambda r: r['id'])
    assert len(repeat) == 200 and before.keys() == repeat.keys()
    for i, r in repeat.items():
        assert r['recorded'] == before[i]['checker_cpu'] and r['worker_cpu'] == before[i]['cpu']
    def flagged(f):
        return sorted(i for i, r in repeat.items() if r['recorded'] > f*r['now']+.05
                      and r['recorded']-r['now']>.1)
    assert flagged(ratio) == sorted(log['y2018']['proven_ids'])
    control_run = read('cnf-opus-dec21-pm-review/timer-control.json')
    checks = control_run['new']['rows']
    assert len(checks) == 21 and all(r['ok'] for r in checks)
    for r in checks:
        assert r['verdict'] == {'timeout':'cert:timeout', 'failing':'cert:FAIL'}.get(r['control'],'cert:ok')
        ref = r['self_last_report'] if r['control']=='timeout' else r['self']
        assert abs(r['charged']-ref) <= (.05 if r['control']=='timeout' else .03)
    return dict(child_controls=len(checks), control_max_ratio=ratio, diagnostic_flags={str(f):len(flagged(f)) for f in (1.427, ratio, 2, 3)},
                nominal_fits=sum(r['total']<=10 for r in before.values()),
                mixed_trial_fits=sum(round(r['now']+r['worker_cpu'], 3)<=10 for r in repeat.values()),
                historical_fits_verified=None)


def inventory():
    rows = read('d21-13-*/objects.json')
    assert len(rows_by(rows, lambda r:r['sha256'])) == 443
    copies = 0
    for row in rows:
        loc = row['tracked_duplicate']
        if not loc:
            continue
        if '!' in loc:
            path, member = loc.split('!')
            with tarfile.open(ROOT/path) as tf:
                data = tf.extractfile(member).read()
        elif loc.endswith(' (gunzip)'):
            data = gzip.decompress((ROOT/loc.removesuffix(' (gunzip)')).read_bytes())
        else:
            data = (ROOT/loc).read_bytes()
        assert sha256(data).hexdigest() == row['sha256'] and len(data) == row['size']
        copies += 1
    index = read('d21-15-*/index.json')['index']
    paths = {p for item in index for p in item['paths_resolve']}
    assert len(index) == 15 and all((ROOT/p).exists() for p in paths)
    return dict(index_paths=len(paths), tracked_duplicate_digests=copies, listed=Counter(r['kind'] for r in rows),
                listed_unique_witness_bytes=sum(r['size'] for r in rows if r['kind']=='witness'))


def compare(tree):
    for n in ('02','03','06','07','08','09','10','11','12','14'):
        key = 'd21-'+n+'-*/*.json'
        a, b = read(key), read(key, tree/'experiments/results')
        if n == '02':
            for controls in (a['controls'], b['controls']):
                for v in controls.values():
                    v.pop('reason', None)  # includes the temporary directory
        if n == '03':
            for control in (a,b):
                trials = control['new']['rows']
                assert len(trials) == 21 and all(r['ok'] for r in trials)
                assert all(not r['ok'] for r in control['old']['rows'] if r['control']=='sibling')
            continue
        if n == '09':
            for v in (a,b):
                v.pop('scratch_now',None)
        if n == '10':
            for v in (a,b):
                for e in v['evidence_02403_02535'].values():
                    e.pop('x238_own_witness',None)
                    e.pop('later_runs_files_not_substitutes',None)
        assert a == b, n


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    if len(sys.argv)>1:
        compare(Path(sys.argv[1]))
    print(json.dumps(dict(deposits=count_sources(), timer=timing(), inventory=inventory()), sort_keys=True, indent=2))
