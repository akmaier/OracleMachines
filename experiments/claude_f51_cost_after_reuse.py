"""F51: where the split's time goes after F47 + F48 reuse.

Repeats F37's phase breakdown (claude_f37_kernel_cost.phases: process-time
timers on discover and replay through claude_cycle_repair.ORIGINAL, and on
selector_route) with F47's cached discover and F48's cached replay active, on
F29's 12 g = 6 split refutations. A cProfile of the first input lists the
largest remaining self-time functions.

Run from the repository root: python3 -m experiments.claude_f51_cost_after_reuse
Written by Opus (Claude Opus 5.5) for todo.md task F51.
"""
from collections import Counter
import cProfile
import io
import json
from pathlib import Path
import pstats

import experiments.claude_f22_union as F22
import experiments.claude_f29_union as F29
import experiments.claude_f37_kernel_cost as F37
import experiments.claude_f47_discovery_reuse as F47
import experiments.claude_f48_replay_reuse as F48

OUT = Path('experiments/results/claude-f51-cost-after-reuse')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = set()
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['panel'] == 'six_groups' and r['new'] and r['new_step'] == 'f16_split':
                names.add(r['name'])
    rows, profile_text = [], None
    for x in F29.inputs():
        if x['panel'] != 'six_groups' or x['name'] not in names:
            continue
        with F47.reuse(), F48.reuse():
            row = dict(name=x['name'], **F37.phases(x['raw']))
            if profile_text is None:
                pr = cProfile.Profile()
                pr.enable()
                F22.groups_step(x['raw'], Counter())
                pr.disable()
                buf = io.StringIO()
                pstats.Stats(pr, stream=buf).sort_stats('tottime').print_stats(15)
                profile_text = buf.getvalue()
        rows.append(row)
        print(json.dumps(row), flush=True)
    tot = Counter()
    for r in rows:
        for k in ('total_cpu', 'discover_cpu', 'replay_cpu', 'selector_route_cpu', 'kernels'):
            tot[k] += r.get(k, 0)
    rest = tot['total_cpu'] - tot['discover_cpu'] - tot['replay_cpu'] - tot['selector_route_cpu']
    summary = dict(inputs=len(rows), totals={k: round(v, 2) for k, v in tot.items()},
                   per_kernel={k: round(tot[k] / tot['kernels'], 4)
                               for k in ('total_cpu', 'discover_cpu', 'replay_cpu', 'selector_route_cpu')},
                   share={k: round(tot[k] / tot['total_cpu'], 3)
                          for k in ('discover_cpu', 'replay_cpu', 'selector_route_cpu')},
                   rest_share=round(rest / tot['total_cpu'], 3))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    (OUT / 'profile.txt').write_text(profile_text or '')
    print(json.dumps(summary, indent=1))
    print(profile_text)


if __name__ == '__main__':
    main()
