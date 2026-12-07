"""F25: test F18's g = 6 extrapolation -- split kernels and CPU without the 10 s cutoff.

F18 predicted that at g = 6 the split needs 3 * 2^5 = 96 joint minimal covers
(over the 64 cap) and more than the ten-second budget. Here: F18's base and
cross-table generator at g = 6, 60 inputs with a new seed (20261213), the
group step of F22/F23 (F16 group step under the F21 tie-break) with the split
cap raised to 128 and the CPU limit raised to 300 s (a safety stop, recorded
as 'budget'). Truth: Z3. Recorded per input: verdict, CPU, joint states,
split kernels solved.

Run from the repository root: python3 -m experiments.claude_f25_six_groups
Written by Opus (Claude Opus 5.5) for todo.md task F25.
"""
from collections import Counter
import json
from pathlib import Path
import random
import statistics

import experiments.claude_f16_union as F16
import experiments.claude_f22_union as F22
import experiments.cnf_two_center_router as R
import experiments.measure_cnf_one_type_repair as T
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash

OUT = Path('experiments/results/claude-f25-six-groups')
G, SEED, CAP, LIMIT = 6, 20261213, 128, 300


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    F16.SPLIT_CAP, T.CPU_BUDGET = CAP, LIMIT
    rng = random.Random(SEED)
    names = ['a0', 'a1', 'N', 'P']
    raw0, ports = base(G)
    rows = []
    for n in range(60):
        k = rng.randint(G - 1, 2 * G)
        tset = []
        for _ in range(k):
            i, j = sorted(rng.sample(range(G), 2))
            tset.append((i, rng.choice(names), j, rng.choice(names)))
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        cnf = R.physical_normalize(raw, Counter())
        truth = oracle(cnf)
        res = T.trial(raw, truth, F22.groups_step, cutoff=True)
        w = res['work']
        row = dict(name=f'g6_{n}', tables=tset, sha256=source_hash(cnf), truth=truth, status=res['status'],
                   cpu=round(res['cpu_seconds'], 3), joint_state=w['step_detail_joint_state'],
                   kernels=w['split_kernels_solved'], refuted=w['split_refuted'], over_cap=w['split_over_cap'],
                   no_clash=w['split_no_clash'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{v}|inputs'] += 1
        s[f'{v}|{r["status"]}'] += 1
        s['over_cap'] += r['over_cap'] > 0
        s['decided_over_10s'] += r['status'] == 'decided' and r['cpu'] > 10
    refuted = [r for r in rows if r['refuted']]
    joint = [r for r in rows if r['joint_state'] and r['status'] == 'decided']
    summary = dict(counts=dict(sorted(s.items())),
                   split_kernels=sorted({r['kernels'] for r in refuted}),
                   split_cpu=dict(median=statistics.median(r['cpu'] for r in refuted), max=max(r['cpu'] for r in refuted))
                   if refuted else None,
                   joint_cpu=dict(median=statistics.median(r['cpu'] for r in joint), max=max(r['cpu'] for r in joint))
                   if joint else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
