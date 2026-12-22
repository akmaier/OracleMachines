"""H22-03: the 41 X251 W6 misses (v7k17 timeouts in x251-php-table/w6), one by one.
Evidence per miss from H22-02's crosswalk (every supporting call, timeout / historical flags) and, for every call, the
worker and checker readings from that call's OWN receipt as the run wrote it:
  D17-01 / D17-02 / S19-02  runs.jsonl (F21-01's receipt tables and join keys)
  R19-02                    r19-02-low-load/runs.jsonl (not D20-02's later reconstruction)
  S19-07, T19-24-S19-07     s19-07-wphp-sat/run.json, t19-24-quiet/s19-07/run.json (worker only, no checker reading)
  AJ11                      aj11-quiet-remainder/run.json (per arm: cpu, checker_cpu)
A call qualifies when it succeeded and worker + checker CPU, both numbers from the same receipt, total <= 10.0 s.
Groups (disjoint): fit (>= 1 qualifying call); other completed (a non-timeout success, none qualifying); timeout only;
no witness here (label from W6 truth). Each group split SAT / UNSAT.
Combining times from different trials is rejected: for every miss the best worker reading and the best checker reading
over DIFFERENT calls are combined only to show what such a mix would claim; where the mix would fit but no single call
does, the original stays outside the fit group and is listed.
Output: experiments/results/h22-03-x251-misses/misses.json.
Run from the repository root: python3 -m experiments.claude_h22_03_x251_misses   (after claude_h22_02_crosswalk)
Written by Opus (Claude Opus 5.5) for todo.md task H22-03.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f21_01_timing_join as F01

R = Path('experiments/results')
OUT = R / 'h22-03-x251-misses'
LIMIT = 10.0


def jl(p):
    return [json.loads(l) for l in (R / p).read_text().splitlines() if l.strip()]


def tables():
    rec = F01.receipts()
    t = {run: (rec[run][0], rec[run][1]) for run in ('D17-01', 'D17-02', 'S19-02')}
    t['R19-02'] = (F01.keyed(jl('r19-02-low-load/runs.jsonl'), lambda r: (r['id'], r['pair'], r['arm'])), 'cpu')
    for run, p in (('S19-07', 's19-07-wphp-sat/run.json'), ('T19-24-S19-07', 't19-24-quiet/s19-07/run.json')):
        t[run] = (F01.keyed(json.loads((R / p).read_text()), lambda r: (r['id'], None, r['arm'])), 'cpu')
    aj = {}
    for r in json.loads((R / 'aj11-quiet-remainder/run.json').read_text())['rows']:
        for arm in ('v7k23', 'v7k23t', 'v7k25'):
            if arm in r:
                aj[(r['id'], None, arm)] = dict(r[arm], id=r['id'], arm=arm)
    t['AJ11'] = (aj, 'cpu')
    return t


def reading(table, c):
    tab, wf = table
    k = F01.call_key(c['run'] if c['run'] != 'AJ11' else 'X', c['call'])
    r = tab.get(k)
    if r is None:
        return None, dict(receipt='not found', key=list(k))
    w, ch = r.get(wf), r.get('checker_cpu')
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    return r, dict(receipt_key=list(k), result=r.get('result'), worker=w if num(w) else None,
                   checker=ch if num(ch) else None,
                   checker_field='missing' if 'checker_cpu' not in r else ('null' if ch is None else 'number'),
                   total=round(w + ch, 3) if num(w) and num(ch) else None)


def evaluate(calls):
    """Group from single calls only; the cross-trial mix is computed for display and never used for the group."""
    succ = [x for x in calls if not x['timeout']]
    qual = [x for x in calls if x['qualifies']]
    group = 'fit' if qual else 'other completed' if succ else 'timeout only' if calls else 'no witness here'
    ws = [(x['readings']['worker'], i) for i, x in enumerate(succ) if x['readings'].get('worker') is not None]
    cs = [(x['readings']['checker'], i) for i, x in enumerate(succ) if x['readings'].get('checker') is not None]
    best = min(((w + ch, wi, ci) for w, wi in ws for ch, ci in cs if wi != ci), default=None)
    mix = dict(total=round(best[0], 3), worker_call=f"{succ[best[1]]['run']}/{succ[best[1]]['call']}",
               checker_call=f"{succ[best[2]]['run']}/{succ[best[2]]['call']}") if best else None
    return group, qual, succ, mix


def fixture():
    """Inert: two successful calls, neither fits alone (4 + 7, 8 + 3), their mix would (4 + 3)."""
    mk = lambda call, w, ch: dict(run='FIX', call=call, timeout=False, readings=dict(worker=w, checker=ch, total=w + ch), qualifies=w + ch <= LIMIT)
    group, qual, _, mix = evaluate([mk('a', 4.0, 7.0), mk('b', 8.0, 3.0)])
    ok1 = group == 'other completed' and not qual and mix['total'] == 7.0
    group2, qual2, _, _ = evaluate([mk('a', 4.0, 7.0), mk('c', 6.0, 3.5)])
    return dict(neither_fits_alone_mix_would=dict(group=group, mix=mix, ok=ok1),
                one_call_fits=dict(group=group2, qualifying=[q['call'] for q in qual2], ok=group2 == 'fit' and len(qual2) == 1),
                ok=ok1 and group2 == 'fit')


def main():
    cw = {r['source']: r for r in json.loads((R / 'h22-02-crosswalk/crosswalk.json').read_text())['rows']}
    w6 = {r['byte_sha256']: r for r in jl('y3-identity-join/sources.jsonl') if r['panel'] == 'w6'}
    x251 = [r for r in jl('x251-php-table/w6/run.jsonl') if r['v7k17']['result'] == 'timeout']
    assert len(x251) == 41
    tabs = tables()
    rows, rejected_mixes = [], []
    for m in sorted(x251, key=lambda r: r['id']):
        h = m['bytes_sha256']
        truth = 'SAT' if w6[h]['truth'] else 'UNSAT'
        c = cw.get(h)
        calls = []
        for s in (c['supporting'] if c else []):
            r, rd = reading(tabs[s['run']], s) if s['run'] in tabs else (None, dict(receipt='run has no receipt table here'))
            ok = (not s['timeout']) and rd.get('total') is not None and rd['total'] <= LIMIT
            calls.append(dict(evidence=s['evidence'], run=s['run'], call=s['call'], status=s['status'], timeout=s['timeout'],
                              verifier=s['verifier'], verdict=s['verdict'], readings=rd, qualifies=ok))
        group, qual, succ, mix = evaluate(calls)
        label = (c['label'] if c else None) or truth
        mix_would_fit = bool(mix and mix['total'] <= LIMIT)
        if mix_would_fit and not qual:
            rejected_mixes.append(dict(w6_id=m['id'], **mix))
        rows.append(dict(w6_id=m['id'], name=m['name'], source=h, label=label, w6_truth=truth, group=group,
                         label_source='checked witness' if succ else ('timeout file' if calls else 'W6 truth (prior label)'),
                         x251_v7k17=m['v7k17'], calls=calls, qualifying_calls=[x['call'] for x in qual],
                         first_qualifying=qual[0]['call'] if qual else None,
                         first_qualifying_reading=qual[0]['readings'] if qual else None,
                         best_single_call_total=min((x['readings']['total'] for x in succ if x['readings'].get('total') is not None), default=None),
                         cross_trial_mix=mix, mix_would_fit_without_single_fit=mix_would_fit and not qual))
    groups = {}
    for g in ('fit', 'other completed', 'timeout only', 'no witness here'):
        rs = [r for r in rows if r['group'] == g]
        groups[g] = dict(total=len(rs), SAT=sum(r['label'] == 'SAT' for r in rs), UNSAT=sum(r['label'] == 'UNSAT' for r in rs),
                         ids=[r['w6_id'] for r in rs])
    expect = {'fit': (7, 5), 'other completed': (0, 4), 'timeout only': (0, 2), 'no witness here': (9, 14)}
    summ = dict(misses=len(rows), groups=groups,
                agrees_with_review={g: (groups[g]['SAT'], groups[g]['UNSAT']) == v for g, v in expect.items()},
                label_vs_w6_truth_mismatch=[r['w6_id'] for r in rows if r['label'] != r['w6_truth']],
                calls_without_receipt=[(r['w6_id'], x['call']) for r in rows for x in r['calls'] if 'receipt' in x['readings']],
                rejected_cross_trial_mixes=rejected_mixes,
                fit_calls=sum(len(r['qualifying_calls']) for r in rows), fixture=fixture())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'misses.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))
    for r in rows:
        if r['group'] != 'no witness here':
            print(r['w6_id'], r['label'], r['group'], r['first_qualifying'], r['first_qualifying_reading'] and r['first_qualifying_reading']['total'],
                  r['best_single_call_total'], r['cross_trial_mix'], len(r['calls']))


if __name__ == '__main__':
    main()
