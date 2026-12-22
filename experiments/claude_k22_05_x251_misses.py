"""K22-05: the 41 X251 W6 misses reconciled with the extended selection (I22-05 + the December 14 records, K22-04).
For every miss (v7k17 timeouts of x251-php-table/w6) each call that has evidence is listed with:
  witness      the role digests of that call's own record: I22-05's ref with the same (source, run, call), or K22-04's
               December 14 trial (same id and arm);
  arm          the historical arm, parsed from the call name (<id>[_pN]_<arm> or <id>__<arm>);
  readings     worker and checker CPU only when bound to the same call: H22-03's reading carries the receipt key
               (id, part, arm) of the receipt it was read from and the run of the ledger it came from; it is used only
               when both equal the call's own (id, part, arm) and run. December 14 trials carry the worker CPU of their own
               record and no checker reading.
Groups under the extended selection: fit (a completed call with both bound readings, worker + checker <= 10.0 s);
checked without fit (a completed call with a checked witness, none fitting); outside (no completed call with a
witness: timeout-only records, or nothing). 02403 and 02582 are listed explicitly.
Copied-receipt tests (in memory): a December 14 trial (02403) given a checker reading copied from a different run with
its original receipt key; the same with the key rewritten to 02403's but the run kept; a whole S19-02 receipt copied
under D17-02 for the same call name; and the fully rewritten copy, which no stored field can tell apart.
Output: experiments/results/k22-05-x251-misses/misses.json.
Run from the repository root: python3 -m experiments.claude_k22_05_x251_misses
Written by Opus (Claude Opus 5.5) for todo.md task K22-05.
"""
from collections import Counter
import copy
from decimal import Decimal
import json
from pathlib import Path
import re

R = Path('experiments/results')
H03 = R / 'h22-03-x251-misses/misses.json'
I05 = R / 'i22-05-aggregate-index/index.json'
K04 = R / 'k22-04-dec14-index/index.json'
OUT = R / 'k22-05-x251-misses'
LIMIT = Decimal('10.0')
DEC14 = 'Dec 14 review (check_w6.py)'


def call_key(call):
    m = re.fullmatch(r'(\d{5})(?:__|_p(\d)_)(\w+)', call)
    return (m.group(1), None if m.group(2) is None else int(m.group(2)), m.group(3))


def bound(c):
    """the readings used for this call, or why they are withheld"""
    rd = c['readings']
    if rd is None:
        return None, 'no receipt'
    if tuple(rd['receipt_key']) != call_key(c['call']):
        return None, f"receipt key {rd['receipt_key']} is not this call's {list(call_key(c['call']))}"
    if rd.get('from_run', c['run']) != c['run']:
        return None, f"reading from run {rd['from_run']}, call in {c['run']}"
    return dict(worker=rd['worker'], checker=rd['checker']), 'bound'


def assess(row, calls):
    out, fit, checked = [], False, False
    for c in calls:
        b, why = bound(c)
        total = None
        if b and c['completed'] and b['worker'] is not None and b['checker'] is not None:
            total = Decimal(str(b['worker'])) + Decimal(str(b['checker']))
        fits = total is not None and total <= LIMIT
        fit |= fits
        checked |= c['completed'] and bool(c['witness'])
        out.append(dict(run=c['run'], call=c['call'], arm=call_key(c['call'])[2], completed=c['completed'], status=c['status'],
                        witness=c['witness'], readings=b, binding=why, total=None if total is None else float(total), fits=fits))
    group = 'fit' if fit else 'checked without fit' if checked else 'outside'
    return group, out


def load():
    h03 = json.loads(H03.read_bytes())['rows']
    i05 = {r['source']: r for r in json.loads(I05.read_bytes())['rows']}
    k04 = json.loads(K04.read_bytes())
    dec = {}
    for t in k04['trials']:
        dec.setdefault(t['original_sha256'], []).append(t)
    return h03, i05, dec


def calls_of(row, i05, dec):
    refs = {(x['run'], x['call']): x for x in i05[row['source']]['refs']} if row['source'] in i05 else {}
    calls = []
    for c in row['calls']:
        x = refs.get((c['run'], c['call']))
        wit = {k: v for k, v in x['roles'].items() if k != 'cnf'} if x else {}
        calls.append(dict(run=c['run'], call=c['call'], status=c['status'], completed=not c['timeout'],
                          witness=wit, readings=dict(c['readings'], from_run=c['run']) if c['readings'] else None))
    for t in dec.get(row['source'], []):
        call = f"{t['id']}__{t['arm']}"
        calls.append(dict(run=DEC14, call=call, status='success' if t['completed'] else 'timeout (no file)', completed=t['completed'],
                          witness={'model.json' if t['label'] == 'SAT' else 'cert.json': t['witness_sha256']} if t['completed'] else {},
                          readings=dict(receipt_key=[t['id'], None, t['arm']], worker=t['worker_cpu'], checker=None, from_run=DEC14)))
    return calls


def fixtures(h03, i05, dec):
    rows = {r['w6_id']: r for r in h03}
    r403, r582, r903 = rows['02403'], rows['02582'], rows['02903']
    base = calls_of(r403, i05, dec)
    donor = next(c for c in r582['calls'] if c['run'] == 'S19-02' and c['call'] == '02582__v7k23')['readings']
    out = []

    def case(name, calls, row, expect):
        g, _ = assess(row, calls)
        out.append(dict(fixture=name, group=g, expected=expect, as_expected=g == expect))

    f = copy.deepcopy(base)
    v7k = next(c for c in f if c['call'] == '02403__v7k')
    v7k['readings']['checker'] = donor['checker']
    v7k['readings']['receipt_key'] = donor['receipt_key']
    case('02403 Dec 14 v7k + checker copied from S19-02 02582__v7k23 (its receipt key kept)', f, r403, 'checked without fit')
    f = copy.deepcopy(base)
    v7k = next(c for c in f if c['call'] == '02403__v7k')
    v7k['readings']['checker'] = donor['checker']
    v7k['readings']['from_run'] = 'S19-02'
    case('02403 Dec 14 v7k + checker copied from S19-02, receipt key rewritten to 02403__v7k, run kept', f, r403, 'checked without fit')
    f = copy.deepcopy(base)
    v7k = next(c for c in f if c['call'] == '02403__v7k')
    v7k['readings']['checker'] = donor['checker']
    case('fully rewritten copy: checker value inserted into the Dec 14 receipt with key and run of that receipt', f, r403, 'fit')
    calls = calls_of(r903, i05, dec)
    src = next(c for c in calls if c['run'] == 'S19-02' and c['call'] == '02903__v7k25')
    fake = copy.deepcopy(src)
    fake['run'] = 'D17-02-copy'
    calls_only_copy = [fake]
    case('02903: S19-02 receipt copied under another run label (D17-02-copy), readings from S19-02', calls_only_copy, r903, 'checked without fit')
    return out


def main():
    h03, i05, dec = load()
    rows = []
    for r in h03:
        calls = calls_of(r, i05, dec)
        group, out = assess(r, calls)
        for c in out:                       # identical witness bytes recorded for other calls of this input
            c['witness_shared_with'] = sorted(f"{o['run']}/{o['call']}" for o in out if o is not c and o['completed'] and c['completed']
                                              and set(o['witness'].values()) & set(c['witness'].values()))
        rows.append(dict(w6_id=r['w6_id'], name=r['name'], source=r['source'], label=r['label'], h22_03_group=r['group'], group=group,
                         in_extended_selection=r['source'] in i05 and isinstance(i05[r['source']]['stage'], int) or bool(dec.get(r['source'])) and any(t['completed'] for t in dec[r['source']]),
                         calls=out, witnesses=sorted({d for c in out if c['completed'] for d in c['witness'].values()}),
                         fitting_calls=[f"{c['run']}/{c['call']}" for c in out if c['fits']],
                         unbound=[f"{c['run']}/{c['call']}: {c['binding']}" for c in out if c['binding'] != 'bound']))
    tab = Counter((r['group'], r['label']) for r in rows)
    groups = {g: dict(total=sum(v for (gg, _), v in tab.items() if gg == g), SAT=tab[g, 'SAT'], UNSAT=tab[g, 'UNSAT'],
                      ids=sorted(r['w6_id'] for r in rows if r['group'] == g)) for g in ('fit', 'checked without fit', 'outside')}
    assert {g: (v['SAT'], v['UNSAT']) for g, v in groups.items()} == {'fit': (7, 5), 'checked without fit': (1, 4), 'outside': (8, 16)}
    by = {r['w6_id']: r for r in rows}
    explicit = {k: dict(group=by[k]['group'], h22_03_group=by[k]['h22_03_group'], witnesses=by[k]['witnesses'], fitting_calls=by[k]['fitting_calls'],
                        calls=[(c['run'], c['call'], c['completed'], c['readings'], c['total']) for c in by[k]['calls']]) for k in ('02403', '02582')}
    fx = fixtures(h03, i05, dec)
    assert all(f['as_expected'] for f in fx), fx
    summ = dict(misses=len(rows), groups=groups,
                moved_from_h22_03={r['w6_id']: f"{r['h22_03_group']} -> {r['group']}" for r in rows
                                   if {'fit': 'fit', 'other completed': 'checked without fit'}.get(r['h22_03_group'], 'outside') != r['group']},
                fit_calls_sharing_witness_bytes=sum(bool(c['witness_shared_with']) for r in rows for c in r['calls'] if c['fits']),
                fit_calls=sum(c['fits'] for r in rows for c in r['calls']),
                calls=sum(len(r['calls']) for r in rows), calls_with_bound_readings=sum(c['binding'] == 'bound' for r in rows for c in r['calls']),
                unbound_calls=[u for r in rows for u in r['unbound']],
                completed_calls_without_witness_digest=[f"{r['w6_id']} {c['run']}/{c['call']}" for r in rows for c in r['calls'] if c['completed'] and not c['witness']],
                explicit=explicit, fixtures=fx)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'misses.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
