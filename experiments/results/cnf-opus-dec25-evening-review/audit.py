"""Audit existing E25 CSVs against the raw log fields. Run from repository root with assertions on."""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path('experiments/results')


def read(name):
    return json.loads((ROOT / name).read_bytes())


def table(name, key):
    with (ROOT / name).open(newline='') as f:
        rows = list(csv.DictReader(f))
    result = {x[key]: x for x in rows}
    assert len(result) == len(rows)
    return result


positions = table('e25-05-timing-companion/positions.csv', 'position')
chosen = table('e25-05-timing-companion/timing_companion.csv', 'match_position')
fields = table('e25-06-exit-witness/fields.csv', 'position')
original = {r['position']: r for r in read('c25-05-timing-inputs/timing_inputs.json')['positions']}
manifest = {m['source']: m for m in read('c25-07-portable-manifest/manifest.json')['manifest']}
records = read('cnf-opus-dec23-evening-review/audit.json')['verified']
retained = {(v['run'], v['call'], v['hashes']['cnf']): v for v in records}
assert len(retained) == len(records) == 252
assert len(manifest) == 312
assert Counter(m['verdict'] for m in manifest.values()) == {'SAT': 169, 'UNSAT': 143}
assert fields.keys() == positions.keys() == original.keys() and len(positions) == 282
assert chosen.keys() <= positions.keys() and len(chosen) == 215
assert {x['source'] for x in chosen.values()} == {h for h, m in manifest.items() if m['timed']}

# Parse each source directly. Check that the retained snapshots are unchanged.
history = read('d25-02-recovery-export/recovery_export.json')['history_references']
raw, pins = {}, {}
for log in sorted({p['log'] for p in positions.values()}):
    path = ROOT / log
    entry, = [v for v in history if v['path'] == str(path)]
    data = path.read_bytes()
    assert data == subprocess.check_output(['git', 'show', entry['commit'] + ':' + str(path)])
    pins[log] = sha256(data).hexdigest()
    if log.endswith('.jsonl'):
        for i, line in enumerate(data.splitlines(), 1):
            raw[f'{log} line {i} $'] = json.loads(line)
    else:
        obj = json.loads(data)
        if 'y2018' in obj:
            label, rows = 'y2018.rows', obj['y2018']['rows']
        elif 'T19-23' in obj:
            label, rows = 'T19-23', obj['T19-23']
        else:
            label, rows = 'rows', obj['rows']
        for i, row in enumerate(rows):
            raw[f'{log} $.{label}[{i}]'] = row
assert len(pins) == 8

selected = Counter()
witnesses = Counter()
counts, matches, nested = Counter(), Counter(), []
clocks, match_clocks, relation = Counter(), Counter(), Counter()
for loc, p in positions.items():
    r, f, old = raw[loc], fields[loc], original[loc]
    key = p['source']
    m = manifest[key]
    assert m['id'] == p['id'] == old['id'] == r.get('id', r.get('name')) == f['id']
    assert key == old['source'] and m['verdict'] == old['verdict']
    assert p['clock'] == old['cls'] == f['clock_class']
    assert p['log'] == old['log'] == f['log'] == loc.split()[0]
    batch = 'T19-23' if p['log'] == 't19-15-23/run.json' else p['log'][:6].upper()
    if 'run' in r:
        tag = f"{m['id']}_{r['run']}"
    elif 'pair' in r:
        tag = f"{m['id']}_p{r['pair']}_{r['arm']}"
    elif 'arm' in r:
        tag = f"{m['id']}__{r['arm']}"
    else:
        tag = m['id']
    assert p['run'] == f['run'] == batch and p['tag'] == f['tag'] == tag
    assert f['cls'] == p['cls'] and ('exit' in r) == (p['exit'] == 'return code 0')
    assert r['result'] == 'certified' and r['replay'] == ('model:ok' if m['verdict'] == 'SAT' else 'cert:ok')
    assert r.get('fits_10s', True) is True
    reading = str(r.get('worker_cpu', r.get('cpu')))
    assert reading == p['final_cpu'] == old['final_cpu'] == f['exec_clock']
    assert str(r['checker_cpu']) == p['checker_cpu']
    # Summing the printed decimals checks transcription only. Pooling is unchanged.
    total = Decimal(reading) + Decimal(p['checker_cpu'])
    assert total <= 10
    present = [k for k in ('total_cpu', 'total') if k in r]
    assert len(present) <= 1
    clock = present[0] if present else 'components only'
    if present:
        assert Decimal(str(r[clock])) == total
    assert f['exec_total'] == (str(r[clock]) if present else '')
    assert p['total_cpu'] == str(r.get('total_cpu', ''))
    clocks[clock] += 1

    event = r.get('exit', {}).get('last_event', {})
    top, inner, wit = r.get('sha256'), event.get('sha256'), r.get('witness_sha256')
    # The truncated K20-21 names are not full digests.
    logs = re.findall(r'"([0-9a-f]{64})"', json.dumps(r))
    assert logs == [h for h in (top, inner, wit) if h] and len(logs) <= 1
    assert f['exec_input_digest'] == (top or '') and f['exec_witness_digest'] == (wit or '')
    if top or inner:
        assert (top or inner) == key == m['set']['roles']['cnf']['sha256']
    support = retained.get((p['run'], p['tag'], key))
    assert bool(support) == bool(f['later_record']) == (p['cls'] != 'unsupported')
    roles = {a: b['sha256'] for a, b in m['set']['roles'].items()}
    receipt = m['set']['receipt']
    if support:
        assert support['label'] == m['verdict']
        expected = ('different_set' if roles != support['hashes'] else
                    'other_run_bytes' if batch != receipt['run'] else
                    'same_run_tag' if tag != receipt['call'] else 'exact')
        assert p['cls'] == expected
    if wit:
        witnesses[m['verdict']] += 1
        assert ('rup' in support['hashes']) == (m['verdict'] == 'UNSAT')
        role = 'model.json' if m['verdict'] == 'SAT' else 'cert.json'
        assert wit == support['hashes'][role] == f['later_witness_sha256']
        assert (wit == roles[role]) == (p['cls'] != 'different_set')
        relation[p['cls']] += 1
    if 'exit' in r:
        assert inner and not support and not wit and r['exit']['returncode'] == 0
        assert event['final'] == 'certified' and event['cpu'] == r['worker_cpu']
        assert f['exec_exit'] == 'returncode 0, final'
        nested.append(dict(position=loc, id=p['id'], input_sha256=inner))
    category = ('logged witness' if wit else 'top-level input only' if top else
                'nested input only' if inner else 'no full digest')
    category += ', retained' if support else ', unmatched'
    counts[category] += 1
    if loc in chosen:
        assert support and roles == support['hashes']
        c = chosen[loc]
        assert (c['receipt_call'], c['receipt_run']) == (receipt['call'], receipt['run'])
        assert (c['match_clock'], c['verdict'], c['id']) == (old['cls'], m['verdict'], m['id'])
        assert c['source'] == key and c['match_total_cpu'] == p['total_cpu']
        assert c['match_final_cpu'] == reading and c['match'] == p['cls']
        assert (c['match_run'], c['match_tag']) == (p['run'], p['tag'])
        selected[m['verdict'], category] += 1
        matches[category] += 1
        match_clocks[clock] += 1

assert counts == {'logged witness, retained': 12, 'top-level input only, retained': 9,
                  'no full digest, retained': 231, 'nested input only, unmatched': 5,
                  'no full digest, unmatched': 25}
assert clocks == {'total_cpu': 37, 'total': 211, 'components only': 34}
assert match_clocks == {'total_cpu': 9, 'total': 203, 'components only': 3}
assert witnesses == {'SAT': 6, 'UNSAT': 6}
assert selected['SAT', 'logged witness, retained'] == selected['UNSAT', 'logged witness, retained'] == 2
assert len(nested) == 5 and relation == {'exact': 4, 'same_run_tag': 4, 'different_set': 4}
print(json.dumps(dict(log_sha256=pins, positions=counts, selected_calls=matches,
                      chosen_by_verdict={v: {k: selected[v, k] for k in matches} for v in ['SAT', 'UNSAT']},
                      whole_models=witnesses['SAT'], certificates_without_proof_digest=witnesses['UNSAT'],
                      logged_witness_classes=relation, nested_input_digests=nested,
                      totals=clocks, selected_totals=match_clocks,
                      pooled=sum(p['clock'].startswith('pooled') for p in positions.values())),
                 indent=2, sort_keys=True))
