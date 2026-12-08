"""F65: the unknown residue of the tenth union at a 60 s budget.

F59 leaves 105 inputs undecided by both the route and the fallback (74 SAT,
31 UNSAT; F24: uniform random 3-CNF residue). A stratified sample of 20
(seed 20261218: 14 SAT, 6 UNSAT, proportional) runs through F59's frozen route
with the CPU budget raised from 10 s to 60 s (trial() checks any verdict).

Run from the repository root: python3 -m experiments.claude_f65_residue_sixty
Written by Opus (Claude Opus 5.5) for todo.md task F65.
"""
import json
from pathlib import Path
import random

import experiments.claude_f59_union as F59
import experiments.measure_cnf_one_type_repair as T

OUT = Path('experiments/results/claude-f65-residue-sixty')
SEED, N_SAT, N_UNSAT = 20261218, 14, 6


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    unknown = []
    for line in (F59.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if not r['new'] and not r['fallback']:
                unknown.append(r)
    assert len(unknown) == 105
    rng = random.Random(SEED)
    sat = sorted((r for r in unknown if r['truth']), key=lambda r: (r['panel'], r['name']))
    uns = sorted((r for r in unknown if not r['truth']), key=lambda r: (r['panel'], r['name']))
    pick = {(r['panel'], r['name']): r for r in rng.sample(sat, N_SAT) + rng.sample(uns, N_UNSAT)}
    rows = []
    saved = T.CPU_BUDGET
    T.CPU_BUDGET = 60
    try:
        for x in F59.inputs():
            r = pick.get((x['panel'], x['name']))
            if r is None:
                continue
            assert r['sha256'] == x['sha256']
            t = T.trial(x['raw'], r['truth'], F59.route, cutoff=True)
            step = next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
            rows.append(dict(panel=x['panel'], name=x['name'], truth=r['truth'], f59_status=r['new_status'],
                             status=t['status'], step=step if t['answer'] is not None else None,
                             cpu=round(t['cpu_seconds'], 3)))
            print(json.dumps(rows[-1]), flush=True)
    finally:
        T.CPU_BUDGET = saved
    summary = dict(inputs=len(rows), decided=sum(r['status'] == 'decided' for r in rows),
                   by_status={s: sum(r['status'] == s for r in rows) for s in sorted({r['status'] for r in rows})},
                   f59_status={s: sum(r['f59_status'] == s for r in rows) for s in sorted({r['f59_status'] for r in rows})})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
