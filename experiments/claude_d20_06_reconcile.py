"""D20-06: one table reconciling AG1's 41 historical source rows (experiments/results/ag1-complement-ledger/ledger.jsonl)
with the 38 selected source-arm pairs of each budget run (D17-02: experiments/results/d17-02-budget/runs.jsonl, S19-02:
experiments/results/s19-02-quiet/runs.jsonl). Per source: truth, role, the three historical flags (AG1 portfolio arm
v7k23 / v7k23t / v7k25 certified with replay ok), and per run and arm the class -- untested (pair not selected: the arm
did not decide it in AG1, or the source was not among D17-02's 15), missing final event (recorded 'timeout', D20-08),
over budget (certified, worker + checker > 10 s), fit (<= 10 s) -- with the measured worker / checker / total CPU.
Margins (10 s - total) summarised separately for SAT and UNSAT fits. Read-only.
Run from the repository root: python3 -m experiments.claude_d20_06_reconcile
Written by Opus (Claude Opus 5.5) for todo.md task D20-06.
"""
import json
from pathlib import Path

OUT = Path('experiments/results/d20-06-reconcile')
ARMS = ('v7k23', 'v7k23t', 'v7k25')
RUNS = (('D17-02', 'experiments/results/d17-02-budget/runs.jsonl'), ('S19-02', 'experiments/results/s19-02-quiet/runs.jsonl'))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    led = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    runs = {name: {(r['id'], r['arm']): r for r in map(json.loads, open(f))} for name, f in RUNS}
    ok = lambda v: v.get('result') == 'certified' and str(v.get('replay', '')).endswith('ok')
    rows = []
    for s in led:
        truth = s['truth'] if isinstance(s['truth'], bool) else {'True': True, 'False': False}.get(str(s['truth']))
        row = dict(id=s['id'], name=s['name'], role=s.get('role'), truth=truth,
                   historical={a: ok(s['portfolio'].get(a, {})) for a in ARMS})
        for name, rr in runs.items():
            per = {}
            for a in ARMS:
                r = rr.get((s['id'], a))
                if r is None:
                    per[a] = dict(cls='untested')
                elif r['result'] != 'certified':
                    per[a] = dict(cls='missing final event', recorded='timeout')
                else:
                    tot = r.get('total_cpu')
                    per[a] = dict(cls='fit' if r.get('fits_10s') else 'over budget', worker=r['worker_cpu'], checker=r.get('checker_cpu'),
                                  total=tot, replay=r.get('replay'), margin=round(10 - tot, 3) if tot is not None else None)
            row[name] = per
        rows.append(row)
    summ = {}
    for name, _ in RUNS:
        from collections import Counter
        c = Counter(row[name][a]['cls'] for row in rows for a in ARMS)
        fits = [(row['truth'], row[name][a]['margin']) for row in rows for a in ARMS if row[name][a]['cls'] == 'fit']
        sat = sorted(m for t, m in fits if t is True)
        unsat = sorted(m for t, m in fits if t is False)
        summ[name] = dict(cells=dict(c), fit_sources=sorted({row['id'] for row in rows for a in ARMS if row[name][a]['cls'] == 'fit'}),
                          sat_fit_pairs=len(sat), sat_margin_min=sat[0] if sat else None, sat_margin_max=sat[-1] if sat else None,
                          unsat_fit_pairs=len(unsat), unsat_margin_min=unsat[0] if unsat else None, unsat_margin_max=unsat[-1] if unsat else None)
    summ['historical'] = dict(sources=len(rows), decided_by_any_arm=sum(any(r['historical'].values()) for r in rows),
                              selected_pairs=sum(1 for r in rows for a in ARMS if r['historical'][a]))
    (OUT / 'table.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))
    for r in rows:
        if any(r['historical'].values()):
            print(r['id'], r['name'], r['role'], r['truth'], ''.join('1' if r['historical'][a] else '0' for a in ARMS),
                  *[f"{n}:" + ','.join(f"{a}={r[n][a]['cls'][:4]}{'' if r[n][a].get('total') is None else '/' + str(r[n][a]['total'])}" for a in ARMS) for n, _ in RUNS])


if __name__ == '__main__':
    main()
