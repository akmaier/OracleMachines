"""Reconcile frozen receipts and replay deposited controls. Run from the repo root."""
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent
ROOT = RESULTS.parents[1]
ARMS = ('v7k23', 'v7k23t', 'v7k25')
files = {}


def read(name):
    raw = (RESULTS / name).read_bytes()
    files[name] = sha256(raw).hexdigest()
    if name.endswith('.jsonl'):
        return [json.loads(line) for line in raw.splitlines()]
    return json.loads(raw)


def ms(seconds):
    value = Decimal(str(seconds)) * 1000
    assert value >= 0 and value == int(value)
    return int(value)


def split(ids):
    ids = set(ids)
    sat = sum(sources[i]['truth'] for i in ids)
    return {'SAT': sat, 'UNSAT': len(ids) - sat}


def check_outcome(row, sid):
    if row['result'] == 'timeout':
        assert row.get('replay') is None and row.get('answer') is None
        return False
    truth = sources[sid]['truth']
    assert row['result'] == 'certified' and row.get('answer', truth) is truth
    assert row['replay'] == ('model:ok' if truth else 'cert:ok')
    return True


def budget(folder):
    rows = read(folder + '/runs.jsonl')
    keys = [(r['id'], r['arm']) for r in rows]
    assert len(rows) == len(set(keys)) and set(keys) == set(pairs)
    fits, totals, first_check = set(), {}, {}
    for key, row in zip(keys, rows):
        sid, arm = key
        prior = pairs[key]
        assert row['name'] == sources[sid]['name']
        assert (row['ag1_cpu'], row['ag1_route']) == (prior['cpu'], prior['route'])
        if not check_outcome(row, sid):
            assert all(k not in row for k in ('checker_cpu', 'total_cpu', 'fits_10s'))
            continue
        total = ms(row['worker_cpu']) + ms(row['checker_cpu'])
        assert total == ms(row['total_cpu']) and row['fits_10s'] == (total <= 10000)
        first_check.setdefault(sid, ms(row['checker_cpu']))
        totals[key] = total
        if total <= 10000:
            fits.add(key)
    # Reconstruct the legacy imputation separately. Its worker and checker can
    # come from different attempts or arms. It is not a bound on future runs.
    imputed = fits | {k for k in pairs.keys() - totals.keys()
                      if ms(pairs[k]['cpu']) + first_check.get(k[0], 0) <= 10000}
    report = read(folder + '/summary.json')
    assert (len(imputed), len({i for i, a in imputed})) == (report['upper_pairs'], report['upper_sources'])
    accepted = {i for i, a in fits}
    assert (len(totals), len(fits), len(accepted)) == (
        report['certified_now'], report['fit_now'], report['fit_sources_now'])
    loads = [r['load'] for r in rows]
    panel = dict(load=[min(loads), max(loads)], certified=len(totals), timeouts=len(rows)-len(totals),
                 within_budget=len(fits), over_budget=len(totals)-len(fits),
                 per_arm={a: split(i for i, arm in fits if arm == a) for a in ARMS},
                 sources=split(accepted), remaining_selected=split(selected-accepted),
                 no_fit=sorted(selected-accepted), imputation_excludes=sorted(selected-{i for i, a in imputed}),
                 imputed_pairs=len(imputed), imputed_sources=len({i for i, a in imputed}),
                 milliseconds={i: {a: totals.get((i, a)) for a in ARMS if (i, a) in pairs}
                               for i in sorted(selected)})
    return panel, totals, fits


def rotations(folder, ids):
    rows = read(folder + '/runs.jsonl')
    required = set(product(ids, range(4), range(2)))
    totals = {sid: {a: [] for a in ARMS[::2]} for sid in ids}
    for r in rows:
        sid, pair, pos = r['id'], r['pair'], r['position']
        required.remove((sid, pair, pos))
        assert r['sha256'] == sources[sid]['sha256']
        assert r['order'] == ('BA' if pair % 2 else 'AB')
        assert r['arm'] == {'A': 'v7k23', 'B': 'v7k25'}[r['order'][pos]]
        if check_outcome(r, sid):
            totals[sid][r['arm']].append(ms(r['cpu']) + ms(r['checker_cpu']))
    assert not required
    return totals


def second_stage():
    stages = read('t19-24-quiet/stages.json')
    gates = {k: [r['gate']['wait'], round(r['gate']['load'][0], 2)] for k, r in stages.items()}
    assert {k for k, (wait, load) in gates.items() if load <= 8} == {'d1702'}
    assert gates['s1901'] == [1200, 21.4]
    rerun = read('t19-24-quiet/s19-01.json')
    assert set(rerun) == {'02582', '02830'}
    earlier = {(r['id'], r['arm']): r for r in read('s19-02-quiet/runs.jsonl')}
    out = {}
    for sid, row in rerun.items():
        first = earlier[sid, row['arm']]
        assert (row['worker_cpu'], row['load']) == (first['worker_cpu'], first['load'])
        out[sid] = {'initial_ms': ms(first['total_cpu'])}
        for checker in ('v11', 'v4_fast'):
            rc, msg, secs = row[checker]
            assert rc == 0 and (msg == 'ACCEPT' if checker == 'v11' else json.loads(msg.splitlines()[0])['verified'])
            combined = ms(row['worker_cpu']) + ms(secs)
            assert combined == ms(row['total_' + checker]) <= 10000
            out[sid][checker + '_ms'] = combined
    return dict(wait_seconds_and_start_load=gates, reused_workers=out)


def ac17_receipts():
    run = read('r19-01-pebbling-low-load/run.json')
    name = run['source']
    original, = [r for r in read('ac17-lineages/manifest.json') if r['name'] == name]
    archive, = [r for r in read('ac17-lineages/eval.jsonl') if r['name'] == name]
    assert original['sha256'] == run['sha256'] and original['truth'] is run['truth'] is False
    expected = set(product(range(3), ('v7j', 'v7k23', 'v7k23t')))
    for row in run['rows']:
        expected.remove((row['round'], row['arm']))
        assert row['result'] == 'certified' and row['replay'] == 'cert:ok' and row['answer'] is False
        assert row['route'] == archive[row['arm']]['route'] and 'checker_cpu' not in row
    assert not expected
    return dict(sha256=run['sha256'], worker_ms=[ms(r['cpu']) for r in run['rows']], checker_ms=None)


def replay_controls():
    old = RESULTS / 'cnf-opus-dec17-review/verify_archive.py'
    opts = dict(cwd=ROOT, text=True)
    counts = json.loads(subprocess.check_output([sys.executable, str(old)], **opts))
    assert counts == dict(model=7, cert=2, false_models_rejected=7, timeout_receipts=14)
    archived = read('cnf-opus-dec17-review/ag1.jsonl')
    assert {(r['source'], r['arm']) for r in archived} == set(product(
        ('02401', '02807', '02870', '02903'), ARMS[::2]))
    for r in archived:
        assert r['sha256'] == sources[r['source']]['sha256']
        assert check_outcome(r, r['source']) == (r['source'] != '02401')
    with tempfile.TemporaryDirectory() as work:
        code = ("from experiments import claude_d17_11_mutations as m; import sys; "
                "m.OUT=m.Path(sys.argv[1])/'out'; m.main(sys.argv[1])")
        mutants = json.loads(subprocess.check_output([sys.executable, '-c', code, work], **opts))
    assert mutants == read('d17-11-mutations/run.json')
    for kind in ('sat', 'unsat'):
        good, bad = mutants[kind + '_valid'], mutants[kind + '_mutant']
        assert (good['returncode'], bad['returncode']) == (0, 1)
        assert good['cnf_sha256'] == bad['cnf_sha256']
    assert 'clause 86 falsified' in mutants['sat_mutant']['output']
    assert 'lemma not RUP' in mutants['unsat_mutant']['output']
    return dict(dec17=counts, dec16_valid=2, dec16_mutants_rejected=2)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    original = read('cnf-opus-dec16-noon/audit.json')['partition']['w6_unresolved']
    sources = {r['id']: r for r in original}
    assert len(sources) == len(original) == len({r['sha256'] for r in original}) == 41
    ag = [r for r in read('ag1-complement-ledger/ledger.jsonl') if r['id'] in sources]
    assert len(ag) == len(sources) and {r['id'] for r in ag} == sources.keys()
    masks = {''.join(s): [] for s in product('+-', repeat=3)}
    pairs = {}
    for r in ag:
        i = r['id']
        assert all(r[k] == sources[i][k] for k in ('sha256', 'truth', 'name'))
        assert set(r['portfolio']) == set(ARMS)
        for arm, v in r['portfolio'].items():
            if check_outcome(v, i):
                pairs[i, arm] = v
        masks[''.join('+' if (i, a) in pairs else '-' for a in ARMS)].append(i)
    assert list(map(len, masks.values())) == [11, 1, 0, 1, 0, 0, 2, 26]
    selected = {i for i, a in pairs}
    assert len(pairs) == 38 and len(selected) == 15
    summary = read('d17-03-ag1-union/summary.json')
    for arm in ARMS:
        ids = sorted(i for i, a in pairs if a == arm)
        assert summary['per_arm'][arm]['ids'] == ids
    for mask, ids in masks.items():
        key = ''.join(sign + arm for sign, arm in zip(mask, ARMS))
        assert sorted(summary['cells'][key]['ids']) == sorted(ids)
    assert sorted(selected) == summary['union']['ids']
    a, ta, fa = budget('d17-02-budget')
    b, tb, fb = budget('s19-02-quiet')
    assert ta.keys() < tb.keys() and fa < fb and len(tb.keys()-ta.keys()) == 26
    assert ta.keys() <= fb
    assert a['imputation_excludes'] == ['02582'] and b['no_fit'] == ['02298', '02401', '02798', '02870']
    early = rotations('d17-01-ag1-repeats', {'02401', '02807', '02870', '02903'})
    late = rotations('r19-02-low-load', {'02401', '02870'})
    for sid, results in early.items():
        assert not results['v7k23']
        assert len(results['v7k25']) == (4 if sid in ('02807', '02903') else 0)
        assert all(t <= 10000 for t in results['v7k25'])
    assert late['02401']['v7k23'] == [4902] and all(not row['v7k25'] for row in late.values())
    assert late['02870']['v7k23'] == [10847, 11755, 11770, 11740]
    controls = replay_controls()
    print(json.dumps(dict(arms=ARMS, mask_ids=masks, source_sha256={i: r['sha256'] for i, r in sources.items()},
                          historical_union=split(selected), historical_remainder=split(sources.keys()-selected),
                          d17_02=a, s19_02=b, d17_01_ms=early, r19_02_ms=late, t19_24=second_stage(),
                          r19_01=ac17_receipts(), controls=controls, input_sha256=files), indent=2, sort_keys=True))
