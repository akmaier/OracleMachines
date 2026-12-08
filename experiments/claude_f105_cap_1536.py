"""F105: cap 1,536 with deduplicated assembly.

F103: with F98's step the split costs about 5 ms per surviving cover, so the
ten-second budget supports about 1,500 covers after reduction. F98's route
with cap 1,536 (10 s) on F80's 14 family-2 UNSAT, F102's 30 dense
third-family UNSAT and F76's 18 g = 10 UNSAT inputs, 3 repeats each
(verdicts checked by trial()); load average recorded per repeat.

Run from the repository root: python3 -m experiments.claude_f105_cap_1536
Written by Opus (Claude Opus 5.5) for todo.md task F105.
"""
import json
import os
from pathlib import Path

import experiments.claude_f98_dedup_split as F98
import experiments.measure_cnf_one_type_repair as T

OUT = Path('experiments/results/claude-f105-cap-1536')
CAP, REPEATS = 1536, 3


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f93_union as F93
    import experiments.claude_f102_dense_third_family as F102
    f80 = {r['name']: r['truth'] for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    f102 = {r['name']: r['truth'] for r in json.loads((F102.OUT / 'run.json').read_text())['rows']}
    t10 = {f"g10_{r['name'].split('_')[1]}": r['truth']
           for r in json.loads(Path('experiments/results/claude-f76-ten-groups/run.json').read_text())['rows']}
    cases = [('family2', x) for x in F80.inputs() if not f80[x['name']]]
    cases += [('dense3', x) for x in F102.inputs() if not f102[x['name']]]
    cases += [('g10', x) for x in F93.ten_group_inputs() if not t10[x['name']]]
    route = F98.route_at(CAP)
    rows, loads = [], []
    for rep in range(REPEATS):
        loads.append(os.getloadavg())
        for s, x in cases:
            t = T.trial(x['raw'], False, route, cutoff=True)
            rows.append(dict(rep=rep, set=s, name=x['name'], status=t['status'], cpu=round(t['cpu_seconds'], 3)))
        print(json.dumps(dict(rep=rep, decided=sum(r['status'] == 'decided' for r in rows if r['rep'] == rep))), flush=True)
    summary = {}
    for s in ('family2', 'dense3', 'g10'):
        per = []
        for rep in range(REPEATS):
            rs = [r for r in rows if r['rep'] == rep and r['set'] == s]
            dec = [r['cpu'] for r in rs if r['status'] == 'decided']
            per.append(dict(decided=len(dec), inputs=len(rs), max_cpu=max(dec) if dec else None,
                            under_1_5s_margin=sum(c > 8.5 for c in dec)))
        summary[s] = per
    summary['loads'] = loads
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
