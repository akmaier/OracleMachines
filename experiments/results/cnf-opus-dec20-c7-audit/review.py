"""Reconcile the archived C7 tables. No worker, generation or proof search."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import random
import subprocess
import tarfile

RESULTS = Path(__file__).resolve().parent.parent
digests = {}


def read(name):
    raw = (RESULTS / name).read_bytes()
    digests[name] = sha256(raw).hexdigest()
    if name.endswith('.jsonl'):
        return [json.loads(line) for line in raw.splitlines()]
    return json.loads(raw)


def index(rows, prefix=''):
    by_id = {}
    for row in rows:
        key = row['id']
        assert key.startswith(prefix)
        sid = key[len(prefix):]
        assert sid and sid not in by_id, key
        by_id[sid] = row
    return by_id


def validate_call(row, truth):
    assert row['result'] == 'certified' and row['answer'] is truth
    assert row['replay'] == ('model:ok' if truth else 'cert:ok')
    assert 0 < row['cpu'] <= 10


def reject(fn, *args):
    try:
        fn(*args)
    except AssertionError:
        return
    raise AssertionError('An altered record passed')


def compare_stored_inputs(sample_hashes):
    # Freeze the set of archive paths, so later deposits cannot change this check.
    revision = '014aff4d0cb63832666d5b387506d326f98419ac'
    files = subprocess.check_output(
        ['git', 'ls-tree', '-r', '--name-only', revision, '--', '.'],
        cwd=RESULTS, text=True).splitlines()
    seen = []
    for name in files:
        path = RESULTS / name
        if name.endswith('.tar.gz'):
            with tarfile.open(path) as archive:
                for member in archive:
                    if member.isfile() and member.name.endswith('.cnf'):
                        seen.append(sha256(archive.extractfile(member).read()).hexdigest())
        elif name.endswith('.cnf.gz'):
            seen.append(sha256(gzip.decompress(path.read_bytes())).hexdigest())
        elif name.endswith('.cnf'):
            seen.append(sha256(path.read_bytes()).hexdigest())
    matches = set(seen) & sample_hashes
    assert len(seen) == 295 and len(set(seen)) == 249 and not matches
    return dict(revision=revision, files=len(seen), distinct=len(set(seen)), matched=len(matches))


def review():
    cells = index(read('ac16-ordered-cells/run.jsonl'))
    w6 = index(read('x251-php-table/w6/run.jsonl'))
    old = index(read('x149-v7k-w6/run.jsonl'))
    assert len(cells) == 3576 and len(w6) == 3500 and old.keys() == w6.keys()
    assert {k for k in cells if k.startswith('w6:')} == {'w6:' + i for i in w6}
    for row in cells.values():
        first = next(('C' + str(j) for j in range(7) if row['member']['C' + str(j)] is True), 'C7')
        assert row['cell'] == first
    hashes = {i: r['bytes_sha256'] for i, r in w6.items()}
    assert len(set(hashes.values())) == 3500
    historical = set()
    for i, r in w6.items():
        assert all(r[k] == old[i][k] for k in ('bytes_sha256', 'truth', 'name'))
        assert r['truth'] is cells['w6:' + i]['truth']
        v = r['v7k17']
        if v['result'] == 'timeout':
            historical.add(i)
        else:
            assert v['result'] == 'certified' and v['answer'] is r['truth']
    prior = index(read('cnf-opus-dec16-noon/audit.json')['partition']['w6_unresolved'])
    assert len(historical) == 41 and historical == prior.keys()
    assert all(prior[i]['sha256'] == hashes[i] for i in historical)

    frame = sorted(i for i, r in cells.items() if r['cell'] == 'C7')
    extras = [i for i in frame if not i.startswith('w6:')]
    assert len(frame) == 3243 and len(extras) == 8 and all(i.startswith('ac4:') for i in extras)
    eligible = {i for i in historical if 'w6:' + i in frame}
    assert len(eligible) == 30
    sample = random.Random('s19-13').sample(frame, 200)
    initial = index(read('s19-13-c7-z3/run.json')['rows'], 'w6:')
    assert sample == ['w6:' + i for i in initial]
    batch = read('y20-18-c7-union/run.json')
    calls = index(batch['rows'])
    assert list(calls) == list(initial) and len(calls) == 200
    assert not (calls.keys() & historical)
    assert not ({hashes[i] for i in calls} & {hashes[i] for i in historical})

    fast, offline, unchecked, unknown = set(), set(), set(), set()
    for i, r in calls.items():
        truth = w6[i]['truth']
        assert r['truth'] is truth and r['name'] == w6[i]['name']
        if r['result'] == 'timeout':
            assert r['answer'] is None and r.get('replay') is None
        else:
            validate_call(r, truth)
            fast.add(i)
        s = initial[i]
        if s['result'] == 'SAT':
            assert s['checked'] is True and truth
            offline.add(i)
        elif s['result'] == 'UNSAT (z3, unchecked)':
            assert not truth
            if s['checked'] is True:
                assert s['v89'] == 'UNSAT'
                offline.add(i)
            else:
                assert s['v89'] == 'timeout'
                unchecked.add(i)
        else:
            assert s['result'] == 'unknown (120 s)' and s['checked'] is False
            unknown.add(i)
    assert len(fast) == batch['decided'] == 199 and calls.keys() - fast == {'02780'}
    assert Counter(calls[i]['route'] for i in fast) == batch['routes']
    assert len(offline) == 187 and offline < fast
    assert len(unchecked) == 4 and len(unknown) == 9 and '02780' in unknown
    later = index(read('t19-13-long/run.json'), 'w6:')
    assert later.keys() == unchecked | unknown
    extra = {i for i, r in later.items() if r['checked'] is True}
    assert extra == {'03120', '02253', '03085'} and extra < unchecked
    for i, r in later.items():
        assert r['s19_13'] == initial[i]['result']
        assert r['v89'] == ('UNSAT' if i in extra else 'timeout')
    follow = index(read('u19-21-c7-z3-bve/run.json')['rows'], 'w6:')
    assert follow.keys() == later.keys() - extra
    labels = {i for i, r in follow.items() if r['z3']['z3'] == 'unsat'}
    assert labels == {'03117', '03161', '02780'}
    assert all(follow[i]['z3']['drat_inputs_match'] is False for i in labels)
    assert all(follow[i]['z3']['z3'] == 'unknown' for i in follow.keys() - labels)
    earlier = read('w20-correction-c7/run.json')
    assert earlier['rows'].keys() == follow.keys() - labels
    assert earlier['rows_z3_only'].keys() == labels
    targeted = earlier['rows'] | earlier['rows_z3_only']
    for i, r in targeted.items():
        validate_call(r, w6[i]['truth'])
    assert targeted['02780']['cpu'] == 7.961 and calls['02780']['load'] == 26.9
    assert all('checker_cpu' not in r and 'sha256' not in r for r in calls.values())

    # Controls exercise receipt validation only. The original proofs are absent.
    sat = next(r for r in calls.values() if r['truth'])
    unsat = next(r for r in calls.values() if not r['truth'] and r['result'] == 'certified')
    reject(index, [sat, sat])
    reject(validate_call, dict(sat, replay='cert:ok'), True)
    reject(validate_call, dict(unsat, answer=True), False)
    reject(validate_call, dict(unsat, cpu=10.001), False)

    def split(ids):
        yes = sum(w6[i]['truth'] for i in ids)
        return {'SAT': yes, 'UNSAT': len(ids) - yes}

    load = [r['load'] for r in calls.values()]
    stored = compare_stored_inputs({hashes[i] for i in calls})
    return dict(input_sha256=digests, ac16_c7=len(frame), non_w6=extras, stored_inputs=stored,
                historical_c7_misses=split(eligible), historical_all_misses=split(historical),
                sample=split(calls), historical_misses_sampled=sorted(historical & calls.keys()),
                probability_no_c7_miss=round(comb(len(frame)-len(eligible), 200)/comb(len(frame), 200), 8),
                s19_13_checked=split(offline), s19_13_unknown=sorted(unknown),
                s19_13_unchecked=sorted(unchecked), t19_13_extra=sorted(extra), u19_21_labels=sorted(labels),
                w20_targeted=split(targeted), y20_18_recorded=split(fast), y20_18_load=[min(load),max(load)],
                both=split(fast & offline), only_y20=split(fast - offline), only_s19=split(offline - fast),
                neither=sorted(calls.keys() - (fast | offline)), altered_receipts_rejected=4,
                original_sample_sha256_via_manifest={i: hashes[i] for i in calls})


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    print(json.dumps(review(), sort_keys=True, indent=2))
