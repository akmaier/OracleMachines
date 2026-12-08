"""F78: cost of the dispatcher front on many-group inputs.

F64: about 40 % of g = 8/9 SAT CPU goes to the steps F23's dispatcher tries
before the group step. Here every front piece is timed (process time) by
wrapping the names F23.new_route calls -- normalize, c3_route,
parity_route, mixed_route, primal, largest_component, separator_route --
plus the group step (F22.ORIGINAL_GROUPS_STEP as installed by the route) and
the final layer_route, through F75's frozen route on F55's 40 g = 8 and
F62's 40 g = 9 inputs. Recorded per input: CPU per piece, which step
decided, and whether the dispatcher ran the group step first.

Run from the repository root: python3 -m experiments.claude_f78_front_cost
Written by Opus (Claude Opus 5.5) for todo.md task F78.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f68_union as F68
import experiments.claude_f75_union as F75
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f78-front-cost')
PIECES = ('normalize', 'c3_route', 'parity_route', 'mixed_route', 'primal', 'largest_component', 'separator_route')


def timed(name, fn, acc):
    def wrapper(*a, **k):
        t0 = process_time()
        try:
            return fn(*a, **k)
        finally:
            acc[name] += process_time() - t0
    return wrapper


def profile(raw):
    acc = Counter()
    saved = {n: getattr(F23, n) for n in PIECES}
    saved_layer = R.layer_route
    for n in PIECES:
        setattr(F23, n, timed(n, saved[n], acc))

    def route(raw, work):
        inner = F22.ORIGINAL_GROUPS_STEP
        F22.ORIGINAL_GROUPS_STEP = timed('group_step', inner, acc)
        try:
            return F23.new_route(raw, work)
        finally:
            F22.ORIGINAL_GROUPS_STEP = inner

    import experiments.claude_f70_state_search as F70
    import experiments.claude_f72_kernel_memo as F72
    import experiments.claude_f73_collapse_groups as F73
    import experiments.claude_f16_union as F16
    import experiments.claude_f58_replay_prefix as F58
    try:
        w = Counter()
        t0 = process_time()
        saved_gs, saved_cap = F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP
        F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP = F73.collapse_step, 512
        try:
            with F72.kernel_memo(), F58.hoisted():
                answer, _ = route(raw, w)
        finally:
            F22.ORIGINAL_GROUPS_STEP, F16.SPLIT_CAP = saved_gs, saved_cap
        acc['total'] = process_time() - t0
    finally:
        for n in PIECES:
            setattr(F23, n, saved[n])
        R.layer_route = saved_layer
    step = next((k[5:] for k in w if k.startswith('step_') and not k.startswith('step_detail')), None)
    return answer, step, w['groups_first'], {k: round(v, 3) for k, v in acc.items()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    t8 = {r['name']: r['truth'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
          if r['panel'] == 'eight_groups'}
    t9 = {r['name']: r['truth'] for r in json.loads(Path('experiments/results/claude-f62-nine-groups/run.json').read_text())['rows']}
    cases = [('g8', x, t8[x['name']]) for x in F55.eight_group_inputs()]
    cases += [('g9', x, t9[x['name']]) for x in F68.nine_group_inputs()]
    for g, x, truth in cases:
        answer, step, gf, acc = profile(x['raw'])
        assert answer == truth
        rows.append(dict(set=g, name=x['name'], truth=truth, step=step, groups_first=gf, **acc))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g8', 'g9'):
        for v in (True, False):
            rs = [r for r in rows if r['set'] == g and r['truth'] is v]
            tot = Counter()
            for r in rs:
                for k in ('total', 'group_step', *PIECES):
                    tot[k] += r.get(k, 0)
            summary[f'{g}_{"SAT" if v else "UNSAT"}'] = dict(
                inputs=len(rs), groups_first=sum(r['groups_first'] for r in rs),
                mean={k: round(tot[k] / len(rs), 3) for k in ('total', 'group_step', *PIECES)},
                front_share=round(1 - tot['group_step'] / tot['total'], 3))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
