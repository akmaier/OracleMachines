"""Reconcile previously checked files, recorded labels and timing receipts without solving."""
from collections import Counter, defaultdict
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE.parent


def read(name):
    path, = R.glob(name)
    if path.suffix == '.jsonl':
        return list(map(json.loads, path.read_text().splitlines()))
    return json.loads(path.read_bytes())


def keyed(rows, key):
    by_key = {r[key]: r for r in rows}
    assert len(by_key) == len(rows)
    return by_key


def label(value):
    assert isinstance(value, bool)
    return 'SAT' if value else 'UNSAT'


def counts(items):
    return dict(total=len(items), SAT=sum(x == 'SAT' for x in items.values()),
                UNSAT=sum(x == 'UNSAT' for x in items.values()))


def x253():
    originals = keyed(read('x253-heldout13/j3/run.jsonl'), 'id')
    assert len(originals) == len({x['sha256'] for x in originals.values()}) == 208
    reports = {}
    seen = set()
    for r in read('aj5-hashseed-audit/run.jsonl'):
        key = (r['round'], r['id'])
        assert key not in seen and r['id'] in originals
        seen.add(key)
        for arm in ('v7k23r2', 'v7k23'):
            trial = r[arm]
            assert trial.get('checker_cpu') is None
            if trial['result'] == 'certified':
                result = label(trial['answer'])
                assert reports.setdefault(r['id'], result) == result
    assert len(seen) == 624 and len(reports) == 184
    complete, raw, proof_files = {}, {}, set()
    candidates = json.loads((HERE / 'checked.json').read_bytes())['candidates']
    for c in candidates:
        k = c['id']
        assert c['source'] == originals[k]['sha256']
        assert complete.setdefault(k, c['verdict']) == c['verdict']
        if c['proof']:
            proof_files.add((k, c['proof']))
    identical = []
    folder = 'cnf-opus-dec16-noon/'
    checks = keyed(read(folder + 'proof-checks.json'), 'id')
    for c in read(folder + 'proof-audit.jsonl'):
        k = c['id']
        src = R / folder / 'proofs' / (k + '.cnf')
        proof = src.with_suffix('.rup.gz')
        assert sha256(src.read_bytes()).hexdigest() == c['sha256'] == originals[k]['sha256']
        assert sha256(gzip.decompress(proof.read_bytes())).hexdigest() == c['proof_sha256']
        assert checks[k] == dict(id=k, sha256=c['sha256'], positive=True,
                                 sat_control_rejected=True, bare_empty_rejected=True)
        assert complete.get(k, 'UNSAT') == 'UNSAT'
        if (k, c['proof_sha256']) in proof_files:
            identical.append(k)
        raw[k] = 'UNSAT'
    all_checked = complete | raw
    assert len(raw) == 12 and len(complete) == 46 and len(all_checked) == 54
    assert (raw.keys() & complete.keys()) - set(identical) == {'random3__200_12'}
    missing = {k for k, r in originals.items() if r['truth'] is None}
    assert len(missing) == 50 and missing <= all_checked.keys()
    for k, answer in all_checked.items():
        assert reports.get(k, answer) == answer
        assert k in missing or label(originals[k]['truth']) == answer

    def coverage(answers):
        prior = {k:r for k,r in originals.items() if k not in answers and k not in reports}
        return dict(checked=counts(answers),
                    corroborated=counts({k:answers[k] for k in answers.keys() & reports.keys()}),
                    checked_misses=counts({k:answers[k] for k in answers.keys() - reports.keys()}),
                    reported_only=counts({k:reports[k] for k in reports.keys() - answers.keys()}),
                    neither_by_prior_label=Counter('unknown' if k in missing else label(r['truth'])
                                                   for k,r in prior.items()))

    result = dict(reports=counts(reports), complete=coverage(complete), including_raw=coverage(all_checked),
                  distinct_witness_files=len({c['witness'] for c in candidates}),
                  same_proof_bytes=sorted(identical),
                  previously_unlabelled=counts({k:all_checked[k] for k in missing}),
                  raw_already_covered=sorted(raw.keys() & complete.keys()),
                  raw_only=sorted(raw.keys() - complete.keys()),
                  raw_only_reported=sorted((raw.keys() - complete.keys()) & reports.keys()))
    assert result['raw_only_reported'] == ['random3__200_2']
    assert result['previously_unlabelled'] == dict(total=50, SAT=38, UNSAT=12)
    by_hash = lambda d: {originals[k]['sha256']:v for k,v in d.items()}
    return result, by_hash(complete), by_hash(all_checked)


def archive(complete, all_checked):
    rows = keyed(read('h22-02-*/crosswalk.json')['rows'], 'source')
    prior = {h:r['label'] for h,r in rows.items() if r['credit'] == 'credited'}
    assert len(rows) == 257 and len(prior) == 255
    assert sum(len(r['supporting']) for r in rows.values()) == 557
    calls = [t for r in rows.values() for t in r['supporting']]
    def role_count(records):
        return len({tuple(sorted(t['roles'].items())) for t in records})
    role_counts = dict(all_records=role_count(calls),
                       with_witness=role_count(t for t in calls if len(t['roles']) > 1),
                       excluding_timeouts=role_count(t for t in calls if not t['timeout']))
    assert role_counts == dict(all_records=288, with_witness=287, excluding_timeouts=285)
    for h, row in rows.items():
        assert all(t['roles']['cnf'] == h for t in row['supporting'])
        assert (h in prior) == any(not t['timeout'] for t in row['supporting'])
    assert sorted(rows[h]['w6_id'] for h in rows.keys()-prior.keys()) == ['02498', '02902']
    overlap = rows.keys() & all_checked.keys()
    assert len(overlap) == 4 and overlap <= complete.keys()
    assert all(prior[h] == all_checked[h] for h in overlap)
    w6 = {r['byte_sha256'] for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'}
    assert len(w6) == 3500 and w6.isdisjoint(all_checked)
    return dict(earlier=counts(prior), complete=counts(prior | complete),
                including_raw=counts(prior | all_checked), W6=len(w6 & prior.keys()),
                timeout_only_excluded=2, H22_02_role_sets=role_counts)


def budgets():
    records = read('h22-01-*/ledger.json')['rows']
    assert len(records)==53 and all(r['timing']['total'] <= 10 for r in records)
    roles = {}
    for r in records:
        digests = {k:v['digested_in_receipt'] for k,v in r['roles'].items()}
        category = 'all' if all(digests.values()) else 'json_only' if any(digests.values()) else 'none'
        assert roles.setdefault(r['source'], category) == category == r['category']
    misses = keyed(read('h22-03-*/misses.json')['rows'], 'source')
    assert set(misses) == {r['bytes_sha256'] for r in read('x251-php-table/w6/run.jsonl')
                           if r['v7k17']['result'] == 'timeout'}
    fits = set()
    groups = defaultdict(Counter)
    for h,r in misses.items():
        assert r['label'] == r['w6_truth']
        times = []
        complete = False
        for t in r['calls']:
            if t['timeout']:
                continue
            complete = True
            a = t['readings']
            if a['worker'] is not None and a['checker'] is not None:
                seconds = Decimal(str(a['worker'])) + Decimal(str(a['checker']))
                times.append(seconds)
                if seconds <= 10:
                    fits.add((h, t['run'], t['call']))
        ok = times and min(times) <= 10
        group = ('fit' if ok else 'other completed' if complete else
                 'timeout only' if r['calls'] else 'no witness here')
        assert group == r['group']
        groups[group][r['label']] += 1
    assert fits == {(r['source'],r['run'],r['call']) for r in records if r['w6_id']}
    return dict(X251=groups, digest_coverage=Counter(roles.values()), fitting_W6_calls=len(fits))


def comparison():
    originals = keyed([r for r in read('y3-identity-join/sources.jsonl') if r['panel']=='w6'], 'id')
    rows = keyed(read('x260-*/w6/run.jsonl'), 'id')
    assert originals.keys() == rows.keys()
    cells = defaultdict(Counter)
    arms = ('v7k18a', 'v7k17')
    for k,r in rows.items():
        assert originals[k]['byte_sha256'] == r['bytes_sha256'] and originals[k]['truth'] is r['truth']
        for a in arms:
            assert r[a]['result'] in ('certified', 'timeout') and r[a].get('checker_cpu') is None
            if r[a]['result'] == 'certified':
                assert r[a]['answer'] is r['truth'] and r[a]['cpu'] <= 10
        x,y = (r[a]['result']=='certified' for a in arms)
        if x != y:
            assert k=='02403' and y
        cells['both' if x and y else 'reference_only' if y else 'neither'][label(r['truth'])] += 1
    repeats = read('x260-*/w6/replay.jsonl')
    assert len(repeats) == 2 and {r['rep'] for r in repeats} == {0,1}
    assert all(r['id']=='02403' and all(r[a]['result']=='certified' and r[a]['answer'] is True
               for a in arms) for r in repeats)
    panels = defaultdict(dict)
    for r in read('x260-*/panels.jsonl'):
        p = panels[r['set'],r['id']]
        assert r['run'] not in p
        p[r['run']] = tuple(r[a]['result']=='certified' for a in ('v7k22e','v7k22g'))
    assert len(panels)==270
    for p in panels.values():
        a,b = p['']
        assert set(p)==({''} if a==b else {'','_r0','_r1'})
        assert len(set(p.values()))==1
    names = {(True,True):'both', (False,False):'neither',
             (True,False):'candidate_only', (False,True):'reference_only'}
    return dict(W6_first=cells, panels_first=Counter(names[p['']] for p in panels.values()),
                W6_repeat_source='02403', W6_checker_readings=0)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    result, complete, all_checked = x253()
    report = dict(X253=result, reviewed_sources=archive(complete, all_checked),
                  timing=budgets(), X260_receipts=comparison())
    print(json.dumps(report, indent=2, sort_keys=True))
