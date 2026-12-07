"""F33: cost-aware split cap instead of the fixed 64 joint covers.

Variant of F23's dispatcher: the split runs with no fixed cap; after each
strong kernel it projects the total from the measured mean CPU per kernel and
abandons the split (declines the group step, so the router fallback still
runs) as soon as elapsed + projected remainder would exceed 95 % of the
ten-second budget. Joint-cover count per input is computed up front from the
captured groups (same capture as the group step, under F21's tie-break).
Panel: F25's 60 g = 6 inputs (seed 20261213) and F32's 80 (60 clean + 20 hit,
seed 20261214), 140 in all. Both arms (fixed cap = F23 unchanged, cost-aware)
run on every input under trial(cutoff=True); verdicts checked against Z3.

Run from the repository root: python3 -m experiments.claude_f33_cost_cap
Written by Opus (Claude Opus 5.5) for todo.md task F33.
"""
from collections import Counter
import json
from pathlib import Path
from time import process_time

import experiments.claude_f16_union as F16
import experiments.claude_f23_union as F23
import experiments.claude_f29_union as F29
import experiments.claude_f32_rule_predictor as F32
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_r4_coupled_guards import add_table
from experiments.measure_cnf_one_bit_bounds import oracle
from experiments.measure_cnf_one_type_repair import CPU_BUDGET, trial

OUT = Path('experiments/results/claude-f33-cost-cap')
SAFETY = 0.95


class Abandon(Exception):
    pass


STATE = {}
ORIGINAL_STRONG = F16.strong_unsat
ORIGINAL_GROUPS = F16.groups_step


def strong_unsat(cnf, cover_ports, work):
    if 'first' not in STATE:
        STATE['first'] = process_time()
    out = ORIGINAL_STRONG(cnf, cover_ports, work)
    STATE['done'] = STATE.get('done', 0) + 1
    now = process_time()
    per = (now - STATE['first']) / STATE['done']
    remaining = STATE['total'] - STATE['done']
    if out and remaining and (now - STATE['t0']) + per * remaining > SAFETY * CPU_BUDGET:
        work['split_abandoned'] += 1
        raise Abandon()
    return out


def joint_count(cnf):
    from experiments.claude_a4_cover_choice import minimal_covers
    from experiments.claude_f7_two_groups import capture_all, group_structure
    groups, _ = capture_all(cnf)
    total = 1
    for c, a, _ in groups:
        st = group_structure(c, a)
        total *= max(1, len(minimal_covers(st['adj']))) if st else 1
    return total


def groups_step(raw, work):
    try:
        STATE['total'] = joint_count(R.physical_normalize(raw, Counter()))
        return ORIGINAL_GROUPS(raw, work)
    except Abandon:
        return None, None


def cost_route(raw, work):
    STATE.clear()
    STATE['t0'] = process_time()
    saved = F16.SPLIT_CAP, F16.strong_unsat, F16.groups_step
    F16.SPLIT_CAP, F16.strong_unsat, F16.groups_step = 10 ** 9, strong_unsat, groups_step
    try:
        # F23 calls F22.groups_step, which calls F16's original group step through
        # F22.ORIGINAL_GROUPS_STEP; route the cost-aware wrapper in through F22 as well.
        import experiments.claude_f22_union as F22
        saved22 = F22.ORIGINAL_GROUPS_STEP
        F22.ORIGINAL_GROUPS_STEP = groups_step
        try:
            return F23.new_route(raw, work)
        finally:
            F22.ORIGINAL_GROUPS_STEP = saved22
    finally:
        F16.SPLIT_CAP, F16.strong_unsat, F16.groups_step = saved


def panel():
    xs = [(x['name'], x['raw']) for x in F29.inputs() if x['panel'] == 'six_groups']
    raw0, ports = base(6)
    for kind, n, tset in F32.panel():
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        xs.append((f'{kind}_{n}', [tuple(c) for c in raw]))
    return xs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, raw in panel():
        truth = oracle(R.physical_normalize(raw, Counter()))
        fixed = trial(raw, truth, F23.new_route, cutoff=True)
        cost = trial(raw, truth, cost_route, cutoff=True)
        row = dict(name=name, truth=truth, joint=STATE.get('total'),
                   fixed=fixed['status'], fixed_cpu=round(fixed['cpu_seconds'], 3),
                   cost=cost['status'], cost_cpu=round(cost['cpu_seconds'], 3),
                   abandoned=cost['work']['split_abandoned'] > 0, refuted=cost['work']['split_refuted'] > 0)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{v}|fixed_decided'] += r['fixed'] == 'decided'
        s[f'{v}|cost_decided'] += r['cost'] == 'decided'
        s['gained'] += r['fixed'] != 'decided' and r['cost'] == 'decided'
        s['lost'] += r['fixed'] == 'decided' and r['cost'] != 'decided'
        s['abandoned'] += r['abandoned']
        s['over_64_refuted'] += r['refuted'] and (r['joint'] or 0) > 64
        s['fixed_budget'] += r['fixed'] == 'budget'
        s['cost_budget'] += r['cost'] == 'budget'
    summary = dict(sorted(s.items()))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
