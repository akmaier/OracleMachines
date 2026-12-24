"""U24-02: the scope of the eight timing logs; the 198 positions outside the 282.
Inputs (read only, pinned): P24-03's log list (each log re-read at its result commit and asserted unchanged at HEAD),
N23-09's records (the 282 qualifying positions are its fit records), W6's source table, R24-08's reconcile (the 312),
S24-03 / S24-04 (per-original class), U24-01's check (the revised inventory: four originals moved by K20-20 events),
S24-08's AS9 statement and T24-08's retained items (compared only).
  positions  all 480 rows of the eight logs, keyed as P24-03 / the afternoon review key them;
  causes     each of the 198 by the fields its own row records, in this order:
               deadline      no final event, exit record kept: SIGXCPU (K20-20 only);
               timeout       result 'timeout': no final event and no exit record, so the cause is not recorded;
               over budget   certified, separate replay ok, worker + checker > 10 s;
               incomplete    certified without a checker reading or without an ok replay;
               no source     certified, replay ok, within 10 s, but the row names a generated instance (n, k, kind,
                             truth) with no W6 id and no digest, so it cannot join a checked original (AS9);
             ambiguous cases kept with what would resolve them: the timeouts' cause, a rerun of the same pair with an
             exit record (K20-20 against D17-02 / S19-02, context only, never transferred), worker readings that are the
             driver's 10.0 placeholder;
  sources    every 64-hex value anywhere in the 198 rows and in each log's non-row fields, its original, the original's
             class in the revised inventory, and whether it would raise that class.
No producer, solver or checker is run.
Output: experiments/results/u24-02-log-scope/scope.json
Run from the repository root: python3 -m experiments.claude_u24_02_log_scope
Written by Opus (Claude Opus 5.5) for todo.md task U24-02.
"""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

R = Path('experiments/results')
OUT = R / 'u24-02-log-scope'
PINS = {'p24-03-serial-trace/serial_trace.json': '763dedca2942f162b52650d55e4b83459ef4bfd4365b4c59842e92602d7f7453',
        'n23-09-timing-records/records.json': 'f89c27ffecef3d455d25ddba06a8d67892f08a0c746e40131418216446f24657',
        'x251-php-table/w6/run.jsonl': '095f20990b226f8a8c320d096ee18bb085c2bfc25af7991616ee89af6524b87c',
        'r24-08-portable-reconcile/reconcile.json': 'f0ddabbe91c2642e6e8bd1946c7d1671d0e9a5c4af1102e98a3a9d3f373695a3',
        's24-03-input-rows/input_rows.json': '02bc69f8cd19cd3e2ba3a7b0b14955b7f83ea04a69a721fca5fc55b8db555727',
        's24-04-remaining-scope/scope.json': '8fd5567e5b8e12da3c65f86dae551ae4803a012c452be510a814e478c13ffd33',
        'u24-01-02830-check/check.json': '004fb8a301548f74cc03ad7edb18b57d7782b473de4e46de3da35b73d4bcd95d',
        't24-08-position-provenance/provenance.json': '41eafbeb878afefe95e37b57a472da1bc2c42a7e2c70eee2072dbaaf19ee6477'}
LIMIT = Decimal('10')
HEX = re.compile(r'[0-9a-f]{64}')


def raw(p):
    b = (R / p).read_bytes()
    if PINS.get(p):
        assert sha256(b).hexdigest() == PINS[p], p
    return b


def blob(rev, path):
    return subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout


def hexes(o, p='$'):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from hexes(v, f'{p}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from hexes(v, f'{p}[{i}]')
    elif isinstance(o, str) and HEX.fullmatch(o):
        yield p, o


def main():
    logs = json.loads(raw('p24-03-serial-trace/serial_trace.json'))['logs']
    rows, headers = {}, {}
    for path, meta in logs.items():
        b = blob(meta['result_commit'], f'experiments/results/{path}')
        assert b == (R / path).read_bytes(), path
        if path.endswith('.jsonl'):
            for i, t in enumerate(b.splitlines(), 1):
                rows[f'{path} line {i} $'] = (meta['run'], json.loads(t, parse_float=Decimal))
            continue
        root = json.loads(b, parse_float=Decimal)
        for field, part in root.items():
            pre = field if isinstance(part, list) else field + '.rows'
            for i, r in enumerate(part if isinstance(part, list) else part['rows']):
                run = field if path.startswith('t19-15-23/') else meta['run']    # the log holds two runs, T19-15 and T19-23
                rows[f'{path} $.{pre}[{i}]'] = (run, r)
            if isinstance(part, dict):
                headers[f'{path} $.{field}'] = {k: v for k, v in part.items() if k != 'rows'}
    assert len(rows) == 480
    recs = json.loads(raw('n23-09-timing-records/records.json'))['records']
    fit = {e['at'] for e in recs if e['fit']}
    nonfit_n23 = [e['at'] for e in recs if not e['fit']]
    assert len(fit) == 282 and fit <= rows.keys() and len(nonfit_n23) == 1

    w6 = {r['id']: r['bytes_sha256'] for r in map(json.loads, raw('x251-php-table/w6/run.jsonl').splitlines())}
    ledger = json.loads(raw('r24-08-portable-reconcile/reconcile.json'))['originals']
    best = {}
    for p in ('s24-04-remaining-scope/scope.json', 's24-03-input-rows/input_rows.json'):
        for h, r in json.loads(raw(p))['originals'].items():
            best[h] = r['best']
    u01 = json.loads(raw('u24-01-02830-check/check.json'))
    moved = set(u01['moved_to_producing_row'].values())
    assert len(moved) == 4

    def cls(h):
        return 'producing row' if h in moved else best.get(h, 'witness digest (R24-08)')
    rank = ['witness digest (R24-08)', 'producing row', 'elsewhere in the producing record: file header', 'table + check',
            'table only', 'short label']

    def cause(run, r):
        res = r.get('result')
        wk = 'worker_cpu' if 'worker_cpu' in r else 'cpu'
        w, c = r.get(wk), r.get('checker_cpu')
        if res == 'deadline':
            e = r['exit']
            assert e['returncode'] == -24 and 'final' not in (e['last_event'] or {})
            return 'deadline', dict(returncode=-24, last=(e['last_event'] or {}).get('stage') or (e['last_event'] or {}).get('attempt'))
        if res == 'timeout':
            assert 'exit' not in r and c is None and 'replay' not in r
            return 'timeout', dict(worker_reading=str(w), placeholder=w == Decimal('10.0'))
        assert res == 'certified', (run, res)
        if c is None or not str(r.get('replay', '')).endswith('ok'):
            return 'incomplete', {}
        tot = w + c
        if tot > LIMIT:
            return 'over budget', dict(worker=str(w), checker=str(c), total=str(tot),
                                       worker_alone_over=w > LIMIT)
        if 'id' not in r and 'name' not in r:
            assert {'n', 'k', 'kind', 'truth'} <= r.keys() and not list(hexes(r))
            return 'no source', dict(instance=f"n={r['n']} k={r['k']} {r['kind']} truth={r['truth']}", total=str(tot))
        return 'within budget, not selected', dict(total=str(tot))

    out, by = [], defaultdict(list)
    for at, (run, r) in rows.items():
        if at in fit:
            continue
        k, info = cause(run, r)
        hdr = headers.get(at.split('.rows[')[0]) if '.rows[' in at else None
        src = w6.get(r['id']) if 'id' in r else (hdr or {}).get('source_sha256')
        x = dict(position=at, run=run, cause=k, info=info, id=r.get('id'), arm=r.get('arm'),
                 source=src, source_via='row id (W6)' if 'id' in r else 'section header' if src else 'none',
                 in_312=src in ledger if src else False, in_n23_09=at in nonfit_n23)
        out.append(x)
        by[k].append(x)
    assert len(out) == 198
    causes = {k: dict(positions=len(v), by_run=dict(Counter(x['run'] for x in v)),
                      originals_in_312=len({x['source'] for x in v if x['in_312']})) for k, v in sorted(by.items())}
    assert causes['deadline']['positions'] == 29 and causes['timeout']['positions'] == 92
    assert causes['over budget']['positions'] == 17 and causes['no source']['positions'] == 60
    assert 'incomplete' not in causes and 'within budget, not selected' not in causes

    # timeouts: the cause is not recorded; context from K20-20's rerun of the same AG1 pairs
    k20 = {(r['id'], r['arm']): (r['result'], r['exit']['returncode']) for at, (run, r) in rows.items() if run == 'K20-20'}
    ctx = Counter()
    for x in by['timeout']:
        if x['run'] in ('D17-02', 'S19-02'):
            ctx[f"{x['run']} timeout / K20-20 {k20[(x['id'], x['arm'])][0]}"] += 1
    placeholder = Counter(x['info']['placeholder'] for x in by['timeout'])
    assert placeholder == {True: 92}
    # over budget detail
    over = [dict(position=x['position'], id=x['id'], arm=x['arm'], **x['info']) for x in by['over budget']]
    assert not any(o['worker_alone_over'] for o in over)
    # AS9
    as9 = by['no source']
    assert {x['position'].split(' ')[1].split('[')[0] for x in as9} == {'$.T19-15'}
    t1915 = [r for at, (run, r) in rows.items() if '$.T19-15[' in at]
    as9_sum = dict(rows=len(t1915), certified=sum(r['result'] == 'certified' for r in t1915),
                   timeouts=sum(r['result'] == 'timeout' for r in t1915),
                   inputs_certified=len({(r['n'], r['k'], r['kind'], r['truth']) for r in t1915 if r['result'] == 'certified'}))
    assert as9_sum == dict(rows=72, certified=60, timeouts=12, inputs_certified=10)
    t08 = json.loads(raw('t24-08-position-provenance/provenance.json'))['summary']['retained']['as9']
    t08_note_wrong = t08['note'] == 'T19-15 AS9 rows are not among the eight timing logs'

    # source fields in the 198 and in the non-row fields
    found = Counter()
    gains, gains_pre = [], []
    for x in out:
        _, r = rows[x['position']]
        for p, h in hexes(r):
            c = cls(h) if h in ledger else 'not a checked original'
            pre = best.get(h, 'witness digest (R24-08)') if h in ledger else None
            assert p in ('$.sha256', '$.exit.last_event.sha256'), p
            gain = h in ledger and rank.index('producing row') < rank.index(c)
            if h in ledger and rank.index('producing row') < rank.index(pre):
                gains_pre.append(dict(position=x['position'], field=p, source=h, before=pre))
            found[(x['run'], p, c, 'raises' if gain else 'no change', w6.get(x['id']) == h)] += 1
            if gain:
                gains.append(dict(position=x['position'], field=p, source=h, cls=c))
    head = []
    for where, hdr in headers.items():
        for p, h in hexes(hdr):
            head.append(dict(where=where, field=p, source=h, in_312=h in ledger, cls=cls(h) if h in ledger else None))
    # against the revised inventory nothing rises; against the classes before the evening review only 02830 does
    assert not gains
    assert {g['source'] for g in gains_pre} == {w6['02830']} and len(gains_pre) == 2
    assert all(g['field'] == '$.exit.last_event.sha256' for g in gains_pre)
    assert all(h['cls'] == 'elsewhere in the producing record: file header' for h in head if h['in_312'])
    fields = [dict(run=k[0], field=k[1], original_class=k[2], effect=k[3], equals_w6_of_row_id=k[4], n=v)
              for k, v in sorted(found.items())]

    summary = dict(
        positions=len(rows), qualifying=len(fit), outside=len(out), causes=causes,
        timeout_context=dict(cause='not recorded: no final event and no exit record', worker_reading='10.0 placeholder in all 92',
                             k20_20_rerun_of_the_same_pair=dict(sorted(ctx.items()))),
        over_budget=dict(positions=len(over), worker_alone_over_10=0, ids=dict(Counter(o['id'] for o in over))),
        as9=dict(as9_sum, where='t19-15-23/run.json $.T19-15 (one of the eight logs)', inputs_in_312=0,
                 t24_08_note_wrong=t08_note_wrong),
        source_fields=dict(in_rows=sum(found.values()), raising_revised=len(gains),
                           raising_before_evening_review=[f"{g['position']} ({g['before']})" for g in gains_pre],
                           headers=head),
        revised_inventory_change='none beyond U24-01 (02830)')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summary, source_fields=fields, over_budget=over,
                                                    positions=out), indent=1, sort_keys=True, default=str) + '\n')
    print(json.dumps(dict(summary=summary, source_fields=fields), indent=1, sort_keys=True, default=str))


if __name__ == '__main__':
    main()
