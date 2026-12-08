"""F96: family 2's last three unknowns with a large cap.

f2_g7_29, f2_g8_19 and f2_g8_20 survive F92 only because 1,120-3,584 covers
remain after pruning and class collapse (cap 1,024). Here: F92's step alone
(F72 memo, F58 hoisted, F42 rule) with cap 4,096 and a 60 s CPU limit, and
the full route with the same cap at 60 s; verdicts checked by trial().
Recorded: status, CPU, kernels assembled, covers pruned.

Run from the repository root: python3 -m experiments.claude_f96_family2_last
Written by Opus (Claude Opus 5.5) for todo.md task F96.
"""
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f58_replay_prefix as F58
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f80_second_family as F80
import experiments.claude_f92_assembled_split as F92
import experiments.measure_cnf_one_type_repair as T

OUT = Path('experiments/results/claude-f96-family2-last')
NAMES = ('f2_g7_29', 'f2_g8_19', 'f2_g8_20')
CAP = 4096


def step(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F72.kernel_memo(), F58.hoisted():
            return F92.assembled_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    route = F72.with_memo(F70.route_with(F92.assembled_step, CAP))
    rows = []
    saved = T.CPU_BUDGET
    T.CPU_BUDGET = 60
    try:
        for x in F80.inputs():
            if x['name'] not in NAMES:
                continue
            a = T.trial(x['raw'], False, step, cutoff=True)
            b = T.trial(x['raw'], False, route, cutoff=True)
            rows.append(dict(name=x['name'], g=x['g'], step=a['status'], step_cpu=round(a['cpu_seconds'], 3),
                             kernels=a['work']['split_kernels_solved'], pruned=a['work']['split_pruned'],
                             route=b['status'], route_cpu=round(b['cpu_seconds'], 3)))
            print(json.dumps(rows[-1]), flush=True)
    finally:
        T.CPU_BUDGET = saved
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
