"""F56: where the split's time goes after F52's per-group memo.

F51's phase breakdown (process-time timers on discover and replay through
claude_cycle_repair.ORIGINAL, on selector_route, and here also on the
router's physical_normalize) with F52's memo active (F47 + F48 scan reuse plus
per-group discovery and replay memoization), on F46's 11 g = 7 refutations
under F42's rule with split cap 128. A cProfile of the first input lists the
largest remaining self-time functions.

Run from the repository root: python3 -m experiments.claude_f56_cost_after_memo
Written by Opus (Claude Opus 5.5) for todo.md task F56.
"""
from collections import Counter
import cProfile
import io
import json
from pathlib import Path
import pstats
from time import process_time

import experiments.claude_cycle_repair as CR
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_f52_group_memo as F52
import experiments.cnf_two_center_router as R
from experiments.claude_f37_kernel_cost import timed

OUT = Path('experiments/results/claude-f56-cost-after-memo')
PHASES = ('discover_cpu', 'replay_cpu', 'selector_route_cpu', 'physical_normalize_cpu')


def phases(raw):
    acc = Counter()
    with F52.memo():
        saved_r = R.discover, R.replay, R.selector_route, R.physical_normalize
        saved_c = dict(CR.ORIGINAL)
        CR.ORIGINAL['discover'] = timed('discover', saved_c['discover'], acc)
        CR.ORIGINAL['replay'] = timed('replay', saved_c['replay'], acc)
        R.discover, R.replay = CR.ORIGINAL['discover'], CR.ORIGINAL['replay']
        R.selector_route = timed('selector_route', saved_r[2], acc)
        R.physical_normalize = timed('physical_normalize', saved_r[3], acc)
        try:
            t0 = process_time()
            w = Counter()
            answer, _ = F52.g7_step(raw, w)
            acc['total_cpu'] = process_time() - t0
            acc['kernels'] = w['split_kernels_solved']
        finally:
            CR.ORIGINAL.clear()
            CR.ORIGINAL.update(saved_c)
            R.discover, R.replay, R.selector_route, R.physical_normalize = saved_r
    assert answer is False
    return {k: round(v, 3) for k, v in acc.items()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    rows, profile_text = [], None
    for x in F50.seven_group_inputs():
        if x['name'] not in names:
            continue
        row = dict(name=x['name'], **phases(x['raw']))
        if profile_text is None:
            with F52.memo():
                pr = cProfile.Profile()
                pr.enable()
                F52.g7_step(x['raw'], Counter())
                pr.disable()
            buf = io.StringIO()
            pstats.Stats(pr, stream=buf).sort_stats('tottime').print_stats(20)
            profile_text = buf.getvalue()
        rows.append(row)
        print(json.dumps(row), flush=True)
    tot = Counter()
    for r in rows:
        for k in ('total_cpu', 'kernels') + PHASES:
            tot[k] += r.get(k, 0)
    # physical_normalize runs inside replay (kernel normalization) and in the selector; shares overlap.
    rest = tot['total_cpu'] - tot['discover_cpu'] - tot['replay_cpu'] - tot['selector_route_cpu']
    summary = dict(inputs=len(rows), totals={k: round(v, 2) for k, v in tot.items()},
                   per_kernel={k: round(tot[k] / tot['kernels'], 4) for k in ('total_cpu',) + PHASES},
                   share={k: round(tot[k] / tot['total_cpu'], 3) for k in PHASES},
                   rest_share=round(rest / tot['total_cpu'], 3))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    (OUT / 'profile.txt').write_text(profile_text or '')
    print(json.dumps(summary, indent=1))
    print(profile_text)


if __name__ == '__main__':
    main()
