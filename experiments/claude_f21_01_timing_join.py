"""F21-01: E21-06's timing columns corrected in a separate report (E21-06's ledger and module are not edited).
E21-06 labelled the checker timing by the METHOD a run supported, so its 62 'recorded' calls counted capability, not
readings. Here every ledger call (E21-06 ledger.json, 290 rows) is joined to its own receipt by (run, original ID, pair
where present, arm) and three columns are kept apart:
  capability  the run's harness could time the checker (D17-01, D17-02, S19-02 via D17-02's module, R19-02 via D17-01's
              replay) -- yes / no;
  reading     the receipt's checker_cpu: a number (0.0 counts as a reading), null, or field missing;
  fit         worker CPU + checker CPU <= 10 s from the SAME receipt, only where both are numbers.
Receipts: d17-01-ag1-repeats/runs.jsonl (worker field 'cpu'), d17-02-budget/runs.jsonl and s19-02-quiet/runs.jsonl
('worker_cpu'), d20-02-r1902-receipts/run.json rows (R19-02, 'worker_cpu'). Join keys must be unique in every receipt
file (duplicates raise), and every capable ledger call must find exactly one receipt.
Tests: the join rejects an injected duplicate receipt; the reading classifier separates a missing field, null and 0.0;
the totals are reconciled with the evening review's 62 / 53 / 41 or the difference is stated.
Run from the repository root: python3 -m experiments.claude_f21_01_timing_join
Written by Opus (Claude Opus 5.5) for todo.md task F21-01.
"""
from collections import Counter
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'f21-01-timing-join'
CAPABLE = {'D17-01', 'D17-02', 'S19-02', 'R19-02'}


class DuplicateJoin(ValueError):
    pass


def keyed(rows, key):
    out = {}
    for r in rows:
        k = key(r)
        if k in out:
            raise DuplicateJoin(f'duplicate receipt key {k}')
        out[k] = r
    return out


def receipts():
    jl = lambda p: [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]
    k_pair = lambda r: (r['id'], r['pair'], r['arm'])
    k_arm = lambda r: (r['id'], None, r['arm'])
    rec = {'D17-01': (keyed(jl('d17-01-ag1-repeats/runs.jsonl'), k_pair), 'cpu'),
           'D17-02': (keyed(jl('d17-02-budget/runs.jsonl'), k_arm), 'worker_cpu'),
           'S19-02': (keyed(jl('s19-02-quiet/runs.jsonl'), k_arm), 'worker_cpu'),
           'R19-02': (keyed(json.loads((R / 'd20-02-r1902-receipts/run.json').read_text())['rows'], k_pair), 'worker_cpu')}
    return rec


def call_key(run, tag):
    if '__' in tag:
        i, arm = tag.split('__', 1)
        return (i, None, arm)
    i, rest = tag.split('_p', 1)
    pair, arm = rest.split('_', 1)
    return (i, int(pair), arm)


def reading(r):
    if 'checker_cpu' not in r:
        return 'field missing'
    v = r['checker_cpu']
    if v is None:
        return 'null'
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return 'number'
    return 'invalid'


def main():
    ledger = json.loads((R / 'e21-06-evidence-ledger/ledger.json').read_text())['rows']
    rec = receipts()
    rows, unmatched = [], []
    for c in ledger:
        run = c['run']
        cap = run in CAPABLE
        row = dict(archive=c['archive'], run=run, call=c['call'], recorded_status=c['recorded_status'], capability=cap)
        if cap:
            k = call_key(run, c['call'])
            table, wf = rec[run]
            r = table.get(k)
            if r is None:
                unmatched.append((run, c['call']))
                row.update(reading='no receipt', fit=None)
            else:
                rd = reading(r)
                w = r.get(wf)
                row.update(join_key=list(k), reading=rd, checker_cpu=r.get('checker_cpu'), worker_cpu=w,
                           fit=(round(w + r['checker_cpu'], 3) <= 10.0) if rd == 'number' and isinstance(w, (int, float)) else None)
        else:
            row.update(reading='not recorded by this run', fit=None)
        rows.append(row)
    if unmatched:
        raise SystemExit(f'capable calls without a receipt: {unmatched}')
    by_run = {}
    for run in sorted({r['run'] for r in rows if r['capability']}):
        rs = [r for r in rows if r['run'] == run]
        by_run[run] = dict(indexed=len(rs), capability=len(rs), readings=sum(r['reading'] == 'number' for r in rs),
                           null=sum(r['reading'] == 'null' for r in rs), fits=sum(r['fit'] is True for r in rs))
    tot = {k: sum(v[k] for v in by_run.values()) for k in ('indexed', 'readings', 'null', 'fits')}
    no_cap = sum(not r['capability'] for r in rows)
    fit_rows = [r for r in rows if r['fit'] is True]
    originals = Counter((r['call'].split('__')[0].split('_p')[0]) for r in fit_rows)
    # tests
    tests = {}
    try:
        keyed([dict(id='x', pair=None, arm='a'), dict(id='x', pair=None, arm='a')], lambda r: (r['id'], r['pair'], r['arm']))
        tests['duplicate join rejected'] = False
    except DuplicateJoin:
        tests['duplicate join rejected'] = True
    tests['missing / null / zero distinguished'] = (reading({}) == 'field missing' and reading({'checker_cpu': None}) == 'null'
                                                    and reading({'checker_cpu': 0.0}) == 'number' and reading({'checker_cpu': 0}) == 'number')
    zero = [r for r in rows if r.get('checker_cpu') == 0]
    review = dict(indexed=62, readings=53, fits=41)
    tests['reconciles with the evening review (62 / 53 / 41)'] = tot['indexed'] == 62 and tot['readings'] == 53 and tot['fits'] == 41
    out = dict(calls=len(rows), capability_calls=sum(r['capability'] for r in rows), no_capability_calls=no_cap, by_run=by_run, totals=tot,
               calls_without_reading=len(rows) - tot['readings'], fit_originals=len(originals), recorded_zero_readings=len(zero),
               review=review, tests=tests, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))
    assert all(tests.values()), tests


if __name__ == '__main__':
    main()
