"""F103: F98's step on F102's dense third family.

F102's 30 UNSAT inputs through F98's route (cap 1,024 after reduction, 10 s),
and F102's 4 over-cap inputs with cap 4,096 at 60 s. Verdicts checked by
trial(); compared with F102's CPU (F93's route).

Run from the repository root: python3 -m experiments.claude_f103_dense_with_dedup
Written by Opus (Claude Opus 5.5) for todo.md task F103.
"""
import json
from pathlib import Path

import experiments.claude_f102_dense_third_family as F102
import experiments.claude_f98_dedup_split as F98
import experiments.measure_cnf_one_type_repair as T

OUT = Path('experiments/results/claude-f103-dense-with-dedup')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = {r['name']: r for r in json.loads((F102.OUT / 'run.json').read_text())['rows']}
    rows = []
    for x in F102.inputs():
        p = prev[x['name']]
        if p['truth']:
            continue
        t = T.trial(x['raw'], False, F98.route, cutoff=True)
        row = dict(name=x['name'], g=x['g'], status=t['status'], cpu=round(t['cpu_seconds'], 3),
                   f102_status=p['status'], f102_cpu=p['cpu'])
        if p['status'] != 'decided':
            saved = T.CPU_BUDGET
            T.CPU_BUDGET = 60
            try:
                u = T.trial(x['raw'], False, F98.route_at(4096), cutoff=True)
            finally:
                T.CPU_BUDGET = saved
            row.update(cap4096_status=u['status'], cap4096_cpu=round(u['cpu_seconds'], 3))
        rows.append(row)
        print(json.dumps(rows[-1]), flush=True)
    dec = [r for r in rows if r['status'] == 'decided']
    summary = dict(inputs=len(rows), decided=len(dec), max_cpu=max(r['cpu'] for r in dec),
                   f102_decided=sum(r['f102_status'] == 'decided' for r in rows),
                   f102_max_cpu=max(r['f102_cpu'] for r in rows if r['f102_status'] == 'decided'),
                   over_cap=[(r['name'], r.get('cap4096_status'), r.get('cap4096_cpu')) for r in rows if 'cap4096_status' in r])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
