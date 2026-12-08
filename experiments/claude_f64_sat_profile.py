"""F64: where joint-state SAT time goes at g = 8 (and g = 9).

F59's route (claude_f59_union.route) on F55's 28 g = 8 SAT inputs and, for
the trend, F62's 30 g = 9 SAT inputs (route with cap 512). One cProfile per
input, aggregated; reported: total CPU, and cumulative CPU of the dispatcher
front (steps before the group step), the group step, and inside it the group
capture (capture_all), group structure and minimal covers, the joint-state
enumeration checks (kept_ok), and the forced-state layer_route (discover,
replay, selector, lift).

Run from the repository root: python3 -m experiments.claude_f64_sat_profile
Written by Opus (Claude Opus 5.5) for todo.md task F64.
"""
from collections import Counter
import cProfile
import json
from pathlib import Path
import pstats
import random

import experiments.claude_f16_union as F16
import experiments.claude_f55_eight_in_dispatcher as F55
import experiments.claude_f59_union as F59
import experiments.claude_f62_nine_groups as F62
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table

OUT = Path('experiments/results/claude-f64-sat-profile')
WATCH = {
    'groups_step': ('claude_f16_union.py', 'groups_step'),
    'capture_all': ('claude_f7_two_groups.py', 'capture_all'),
    'group_structure': ('claude_f7_two_groups.py', 'group_structure'),
    'minimal_covers': ('claude_a4_cover_choice.py', 'minimal_covers'),
    'kept_ok': (None, 'kept_ok'),
    'layer_route': ('cnf_two_center_router.py', 'layer_route'),
    'selector_route': ('cnf_selector_projection.py', 'selector_route'),
    'lift': ('cnf_two_center_router.py', 'lift'),
}


def nine_group_sat():
    rng = random.Random(F62.SEED)
    raw0, ports = base(F62.G)
    names = {r['name'] for r in json.loads((F62.OUT / 'run.json').read_text())['rows'] if r['truth']}
    xs = []
    for n in range(F62.N):
        tset = tables(rng, F62.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        if f'g9_{n}' in names:
            xs.append(dict(name=f'g9_{n}', raw=[tuple(c) for c in raw]))
    return xs


def profile(raw, route):
    pr = cProfile.Profile()
    pr.enable()
    answer, _ = route(raw, Counter())
    pr.disable()
    st = pstats.Stats(pr).stats
    total = sum(v[2] for v in st.values())          # tottime sum = profiled CPU
    out = dict(answer=answer, total=total)
    for k, (f, fn) in WATCH.items():
        out[k] = sum(v[3] for (file, _, name), v in st.items() if name == fn and (f is None or file.endswith(f)))
    return out


def route9(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = 512
    try:
        return F59.route(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sat8 = {r['name'] for r in map(json.loads, (F55.OUT / 'run.jsonl').read_text().splitlines())
            if r['panel'] == 'eight_groups' and r['truth']}
    cases = [('g8', x, F59.route) for x in F55.eight_group_inputs() if x['name'] in sat8]
    cases += [('g9', x, route9) for x in nine_group_sat()]
    rows = []
    for g, x, route in cases:
        p = profile(x['raw'], route)
        assert p.pop('answer') is True
        rows.append(dict(set=g, name=x['name'], **{k: round(v, 3) for k, v in p.items()}))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g8', 'g9'):
        rs = [r for r in rows if r['set'] == g]
        tot = Counter()
        for r in rs:
            for k in ['total', *WATCH]:
                tot[k] += r[k]
        summary[g] = dict(inputs=len(rs), max_total=max(r['total'] for r in rs),
                          mean={k: round(tot[k] / len(rs), 3) for k in ['total', *WATCH]},
                          share={k: round(tot[k] / tot['total'], 3) for k in WATCH},
                          front_share=round(1 - tot['groups_step'] / tot['total'], 3))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
