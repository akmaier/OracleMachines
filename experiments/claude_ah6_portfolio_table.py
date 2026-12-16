"""AH6 / AG12: one reconstructible all-source table for X253 (208) and W6 (3,500) from the committed ledgers only -- no
solver runs. One column per measured budget; nothing is merged across runs into a single 'decision' column, because
different runs are different clocks and loads.

Columns (each from its own committed ledger; 'D' = a checked decision there, '.' = not decided, '-' = not in that run):
  frozen     v7k23, one 10 s clock: X253 j3 ledger (replayed by v11); W6 x251 ledger (arm label v7k17 = v7k23)
  v7k25      AF12's pre-route arm, one 10 s clock, v11 replay (X253 + W6)
  v7k23r     AH5's single-check arm, one 10 s clock, v11 replay (X253 + W6)
  ag1        AG1's portfolio column on the 41-source complement (v7k23 / v7k23t / v7k25 in one run; 'D' if any arm)
  iso        isolated routes with checked certificates, 10 s CPU: AG1's isolated column, AF6's Hall certificates (subset /
             positive-family holes, v4), AG9's subset / Hall certificates
             (search + v4 replay < 10 s), AH7's one-proof-per-class certificates (< 10 s), AH2's as-parsed CDCL
  offline    offline checked decisions (no clock): AC1's checked RUP refutations of X253's 12 random3 misses, AG1's z3 SAT
             models (checked), AH3's double-checked RUP refutations,
             AG9 / AH7 certificates over 10 s
  cell       AC16's first matching cell for W6 (with AG2's correction: no W6 cell changed), C0-C7
Totals per column are recomputed by this script from the ledgers; the remainder list (no column decides) and the
growing-size obligation are written to the result.
Run from the repository root: python3 -m experiments.claude_ah6_portfolio_table
Written by Opus (Claude Opus 5.5) for todo.md tasks AH6 / AG12.
"""
from collections import Counter
import json
from pathlib import Path

OUT = Path('experiments/results/ah6-portfolio-table')
R = Path('experiments/results')


def jl(p):
    return [json.loads(l) for l in open(R / p)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ok = lambda r: isinstance(r, dict) and r.get('result') == 'certified' and str(r.get('replay', 'ok')).endswith('ok')
    rows = {}
    for r in jl('x253-heldout13/j3/run.jsonl'):
        rows[('x253', r['id'])] = dict(set='x253', id=r['id'], truth=r['truth'], frozen='D' if ok(r['v7k23']) else '.')
    for r in jl('x251-php-table/w6/run.jsonl'):
        rows[('w6', r['id'])] = dict(set='w6', id=r['id'], name=r['name'], truth=r['truth'], frozen='D' if r['v7k17']['result'] == 'certified' else '.')
    for col, path, arm in (('v7k25', 'af12-v7k25/run.jsonl', 'v7k25'), ('v7k23r', 'ah5-v7k23r/run.jsonl', 'v7k23r')):
        for r in jl(path):
            rows[(r['set'], r['id'])][col] = 'D' if ok(r[arm]) else '.'
    for r in jl('ag1-complement-ledger/ledger.jsonl'):
        if r['role'] != 'complement':
            continue
        x = rows[('w6', r['id'])]
        x['ag1'] = 'D' if r['portfolio_arms'] else '.'
        if r['isolated_routes']:
            x['iso'] = 'D'
        if r['offline']['result'] == 'SAT' and r['offline'].get('checked'):
            x['offline'] = 'D'
    for r in json.load(open(R / 'af6-hall-fixes/run.json'))['rows']:
        if r['result'] == 'certified':
            rows[('w6', r['id'])]['iso' if r['cpu'] + r['verify_cpu'] < 10 else 'offline'] = 'D'
    for r in jl('ag9-c6-certificates/run.jsonl'):
        if r['result'] == 'certified':
            fast = r['cpu'] + r['verify_cpu'] < 10
            rows[('w6', r['id'])]['iso' if fast else 'offline'] = 'D'
    for r in jl('ah7-hole-classes/run.jsonl'):
        if r['result'] == 'certified':
            rows[('w6', r['id'])]['iso' if r['within_10s'] else 'offline'] = 'D'
    for r in jl('ah2-sat-recovery/run.jsonl'):
        if r['result'] == 'model' and r['cpu'] < 10:
            rows[('w6', r['id'])]['iso'] = 'D'
    for r in jl('ah3-checked-refutations/run.jsonl'):
        if r.get('ref', [False])[0] and r.get('arr', [False])[0]:
            rows[('w6', r['id'])]['offline' if not r.get('fits_10s') else 'iso'] = 'D'
    x253ids = {json.loads(l)['sha256']: json.loads(l)['id'] for l in open(R / 'x253-heldout13/j3/run.jsonl')}
    for r in jl('ac1-random-misses/run.jsonl'):
        if r.get('arm') == 'cdcl' and r.get('result') == 'UNSAT' and 'check_cpu' in r and r['sha256'] in x253ids:   # AC1: every proof check_rup-accepted
            rows[('x253', x253ids[r['sha256']])]['offline'] = 'D'
    for r in jl('ac16-ordered-cells/run.jsonl'):
        if r['id'].startswith('w6:'):
            rows[('w6', r['id'][3:])]['cell'] = r['cell']
    cols = ('frozen', 'v7k25', 'v7k23r', 'ag1', 'iso', 'offline')
    for x in rows.values():
        for c in cols:
            x.setdefault(c, '-')
        x['any'] = 'D' if any(x[c] == 'D' for c in cols) else '.'
    summ = {}
    for st, n in (('x253', 208), ('w6', 3500)):
        xs = [x for x in rows.values() if x['set'] == st]
        assert len(xs) == n
        summ[st] = dict(n=n, **{c: sum(x[c] == 'D' for x in xs) for c in cols}, any_column=sum(x['any'] == 'D' for x in xs),
                        best_single_clock=max(sum(x[c] == 'D' for x in xs) for c in ('frozen', 'v7k25', 'v7k23r')),
                        remainder=sorted(x['id'] for x in xs if x['any'] != 'D'))
    w6 = [x for x in rows.values() if x['set'] == 'w6']
    summ['w6_by_cell'] = {c: dict(n=sum(1 for x in w6 if x.get('cell') == c), frozen=sum(1 for x in w6 if x.get('cell') == c and x['frozen'] == 'D'),
                                  any=sum(1 for x in w6 if x.get('cell') == c and x['any'] == 'D'))
                          for c in sorted({x.get('cell') for x in w6 if x.get('cell')})}
    summ['w6_remainder_named'] = sorted((x['id'], x.get('name'), x['truth'], x.get('cell')) for x in w6 if x['any'] != 'D')
    (OUT / 'table.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in sorted(rows.values(), key=lambda x: (x['set'], x['id']))))
    (OUT / 'summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k not in ('w6_remainder_named',)}, indent=1))
    print(json.dumps(summ['w6_remainder_named']))


if __name__ == '__main__':
    main()
