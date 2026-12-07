"""F24: where F22's remaining union unknowns stop (no route change).

For each input that F22 left unknown (neither the new route nor the fallback
decides it), rerun F22's frozen dispatcher under the same ten-second CPU
budget with every top-level step wrapped by a timer. Records, per input, the
steps entered in order with their CPU seconds, and the stopping step: the
step running when the budget expired, or 'all_declined' when every step
declined within budget. Nested calls (layer_route inside the group step) are
charged to the outermost step.

Steps timed: c3, r6_parity, f3_mixed (exact front), r1_separator (including
U1's gate check), groups (F22 group step), cycle_repair_router (layer_route).

Run from the repository root: python3 -m experiments.claude_f24_unknown_steps
Written by Opus (Claude Opus 5.5) for todo.md task F24.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
from pathlib import Path
from time import process_time

import experiments.claude_f16_union as F16
import experiments.claude_f22_union as F22
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f24-unknown-steps')
TIMED = dict(c3='c3_route', r6_parity='parity_route', f3_mixed='mixed_route', r1_separator='separator_route')


class Timer:
    def __init__(self):
        self.stack, self.log = [], []

    def wrap(self, name, fn):
        def timed(*a, **k):
            outer = not self.stack
            self.stack.append(name)
            t0 = process_time()
            if outer:
                self.log.append([name, None])
            try:
                return fn(*a, **k)
            finally:
                self.stack.pop()
                if outer:
                    self.log[-1][1] = round(process_time() - t0, 3)
        return timed


@contextmanager
def instrumented(timer):
    saved = {attr: getattr(F16, attr) for attr in TIMED.values()}
    saved_groups, saved_layer = F16.groups_step, R.layer_route
    try:
        for name, attr in TIMED.items():
            setattr(F16, attr, timer.wrap(name, saved[attr]))
        F16.groups_step = timer.wrap('groups', F22.groups_step)
        R.layer_route = timer.wrap('cycle_repair_router', saved_layer)
        yield
    finally:
        for attr, fn in saved.items():
            setattr(F16, attr, fn)
        F16.groups_step, R.layer_route = saved_groups, saved_layer


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = {}
    for line in (F22.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[(r['name'], r['sha256'])] = r
    rows = []
    for x in F22.inputs():
        p = prev[(x['name'], x['sha256'])]
        if p['new'] or p['fallback']:
            continue
        timer = Timer()
        with instrumented(timer):
            # F16.new_route resolves groups_step from its module globals, so the
            # timed F22 group step replaces F16's directly (no second tie-break wrapper).
            t = trial(x['raw'], p['truth'], F16.new_route, cutoff=True)
        if t['status'] == 'budget':
            stop = timer.log[-1][0] if timer.log else 'before_first_step'
        else:
            stop = 'all_declined' if t['answer'] is None else 'decided'
        row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], status=t['status'],
                   cpu=round(t['cpu_seconds'], 3), stop=stop, steps=timer.log, f22_status=p['new_status'])
        rows.append(row)
        print(json.dumps(row), flush=True)
    table = defaultdict(Counter)
    cpu = defaultdict(lambda: defaultdict(float))
    for r in rows:
        table[r['panel']][r['stop']] += 1
        table['ALL'][r['stop']] += 1
        for name, sec in r['steps']:
            cpu[r['panel']][name] += sec or 0
            cpu['ALL'][name] += sec or 0
    summary = {panel: dict(stops=dict(sorted(table[panel].items())),
                           step_cpu={k: round(v, 2) for k, v in sorted(cpu[panel].items())},
                           inputs=sum(table[panel].values())) for panel in table}
    out = dict(summary=summary, rows=rows)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
