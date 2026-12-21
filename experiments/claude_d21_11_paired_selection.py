"""D21-11: the 27-ID selection of L20-26's paired comparison (v7k55 vs v7k23), checked from records.
Membership: L20-26 took sorted(L20-24's only_v7k18a | {02503, 02630}); this is compared with the independent definition
(X238 v7k18a decided) - (L20-24 decided) | (L20-24 decided) - (L20-25 decided), deciding = certified, answer = truth,
replay ok (the December 21 recount's receipt()), and with D21-09's reference-only sets.
Rounds and order: three rounds (run 0, 1, 2) per ID, each with both arms; the harness runs v7k55 first when
(run + int(id)) % 2 == 0, else v7k23 first; the row's key order (json keeps insertion order) is the order actually run.
Log: SCRATCH/l2026.out (the run's stdout, one JSON row per finished job) compared with run.json rows, if present.
Recount: per call (successes per arm, by truth) and per original (IDs with >= 1 success per arm, by truth).
Censored observations: a timeout (cpu = 10.0 s, clock reached) is right-censored -- the arm might decide with more time;
an 'error' row is censored too. Missing fields are flagged. No causal claim: the IDs were selected after observing losses.
Run from the repository root: python3 -m experiments.claude_d21_11_paired_selection [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task D21-11.
"""
from collections import Counter
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'd21-11-paired-selection'
ARMS = ('v7k55', 'v7k23')


def jl(p):
    return {r['id']: r for r in (json.loads(l) for l in (R / p).read_text().splitlines() if l.strip())}


def main(scratch=None):
    man = {r['id']: r for r in (json.loads(l) for l in (R / 'y3-identity-join/sources.jsonl').read_text().splitlines()) if r['panel'] == 'w6'}
    truth = {i: m['truth'] for i, m in man.items()}
    hit = lambda r, i: r['result'] == 'certified' and r.get('answer') is truth[i]
    rec = lambda r, i: hit(r, i) and r.get('replay') == ('model:ok' if truth[i] else 'cert:ok')
    x238, l24, l25 = jl('x238-v7k18a/w6/run.jsonl'), jl('l20-24-v7k54-w6/run.jsonl'), jl('l20-25-v7k55-w6/run.jsonl')
    ref = {i for i in x238 if hit(x238[i]['v7k18a'], i)}
    new = {i for i in l24 if rec(l24[i], i)}
    later = {i for i in l25 if rec(l25[i], i)}
    d = json.loads((R / 'l20-26-v7k55-paired/run.json').read_text())
    rows = d['rows']
    ids = sorted({r['id'] for r in rows})
    only = json.loads((R / 'l20-24-v7k54-w6/run.json').read_text())['only_v7k18a']
    memb = dict(ids=len(ids), harness_rule=sorted(set(only) | {'02503', '02630'}) == ids,
                independent_definition=set(ids) == ((ref - new) | (new - later)),
                ref_minus_l20_24=len(ref - new), l20_24_minus_l20_25=sorted(new - later), ref_minus_l20_25=len(ref - later),
                in_selection_but_decided_by_l20_25=sorted(set(ids) & later), ref_minus_l20_25_not_selected=sorted((ref - later) - set(ids)))
    per_id = Counter(r['id'] for r in rows)
    rounds = {i: sorted(r['run'] for r in rows if r['id'] == i) for i in ids}
    order_bad, both_bad = [], []
    for r in rows:
        arms = [k for k in r if k in ARMS]
        exp = list(ARMS) if (r['run'] + int(r['id'])) % 2 == 0 else list(ARMS[::-1])
        if arms != exp:
            order_bad.append((r['id'], r['run'], arms))
        if set(arms) != set(ARMS):
            both_bad.append((r['id'], r['run']))
    first = Counter(next(k for k in r if k in ARMS) for r in rows)
    struct = dict(rows=len(rows), three_rounds_each=all(v == [0, 1, 2] for v in rounds.values()), rows_per_id=sorted(set(per_id.values())),
                  both_arms_every_row=not both_bad, order_matches_rule=not order_bad, order_violations=order_bad, first_arm_counts=dict(first))
    log = None
    if scratch and (Path(scratch) / 'l2026.out').exists():
        ll = [json.loads(l) for l in (Path(scratch) / 'l2026.out').read_text().splitlines() if l.startswith('{"id"')]
        key = lambda r: (r['id'], r['run'])
        lk = {key(r): r for r in ll}
        log = dict(log_rows=len(ll), rows_missing_from_log=sorted(set(map(key, rows)) - set(lk)),
                   log_rows_not_in_run=sorted(set(lk) - set(map(key, rows))),
                   identical=sum(lk.get(key(r)) == r for r in rows))
    calls, orig, cens, miss = {}, {}, Counter(), []
    for a in ARMS:
        c = Counter()
        succ = Counter()
        for r in rows:
            x = r[a]
            t = 'SAT' if truth[r['id']] else 'UNSAT'
            ok = rec(x, r['id'])
            c[(t, 'success' if ok else x['result'])] += 1
            succ[r['id']] += ok
            if x['result'] in ('timeout', 'error'):
                cens[(a, x['result'])] += 1
            if x['result'] == 'certified' and not ok:
                miss.append((r['id'], r['run'], a, 'certified but wrong answer or replay not ok'))
            for f in ('result', 'cpu', 'load'):
                if x.get(f) is None and not (f == 'cpu' and x['result'] == 'error'):
                    miss.append((r['id'], r['run'], a, f'missing {f}'))
            if x['result'] == 'certified' and x.get('checker_cpu') is None:
                miss.append((r['id'], r['run'], a, 'missing checker_cpu'))
        calls[a] = dict(successes=sum(v for (t, k), v in c.items() if k == 'success'),
                        by_truth={t: {k: v for (tt, k), v in c.items() if tt == t} for t in ('SAT', 'UNSAT')})
        orig[a] = succ
    per_orig = {}
    for a in ARMS:
        dec = {i for i, n in orig[a].items() if n}
        per_orig[a] = dict(originals_with_success=len(dec), SAT=sum(truth[i] for i in dec), UNSAT=sum(not truth[i] for i in dec),
                           all_three=sum(1 for i, n in orig[a].items() if n == 3))
    neither = [i for i in ids if not orig['v7k55'][i] and not orig['v7k23'][i]]
    per_orig['neither'] = dict(n=len(neither), SAT=sum(truth[i] for i in neither), UNSAT=sum(not truth[i] for i in neither), ids=neither)
    per_orig['only_v7k23_at_least_twice'] = sorted(i for i in ids if orig['v7k23'][i] >= 2 and not orig['v7k55'][i])
    per_orig['only_v7k55_at_least_twice'] = sorted(i for i in ids if orig['v7k55'][i] >= 2 and not orig['v7k23'][i])
    summ = d['summary']
    agree = dict(decided_calls=summ['decided_calls'] == {a: calls[a]['successes'] for a in ARMS},
                 v7k55_loses=summ['v7k55_loses'] == per_orig['only_v7k23_at_least_twice'], neither=summ['neither'] == neither)
    out = dict(membership=memb, structure=struct, log=log, per_call=calls, per_original=per_orig,
               censored={f'{a}:{k}': v for (a, k), v in sorted(cens.items())}, flags=miss, agrees_with_l20_26_summary=agree,
               caveat='IDs selected after observing losses in unpaired runs; counts describe this selection only')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=list) + '\n')
    print(json.dumps(out, indent=1, default=list))


if __name__ == '__main__':
    main(*sys.argv[1:])
