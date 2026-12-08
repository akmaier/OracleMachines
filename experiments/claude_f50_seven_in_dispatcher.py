"""F50: seven groups inside the dispatcher, with F47 + F48 reuse and split cap 128.

Dispatch: F43's (F42.variant_route: F23's dispatcher with the both-sides rule
in the group step), with F47's discovery-scan reuse and F48's replay-scan
reuse active for the whole route and F16.SPLIT_CAP raised from 64 to 128.
Ten-second CPU budget unchanged; every verdict checked against the oracle and
every model checked by trial().
Inputs: F46's 40 g = 7 inputs (seed 20261215, same order; truth from F46's
rows, re-checked by name) plus F43's 1,049 (hashes asserted against F43's
rows). Fallback: F43's recorded status per hash; fresh runs for the 40 g = 7.
Compared against F43 per identical hash: gained, lost, step changes.

Run from the repository root: python3 -m experiments.claude_f50_seven_in_dispatcher
Written by Opus (Claude Opus 5.5) for todo.md task F50.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f43_union as F43
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f47_discovery_reuse as F47
import experiments.claude_f48_replay_reuse as F48
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f50-seven-in-dispatcher')
CAP = 128


def route(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F47.reuse(), F48.reuse():
            return F42.variant_route(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def seven_group_inputs():
    rng = random.Random(F46.SEED)
    raw0, ports = base(F46.G)
    xs = []
    for n in range(F46.N):
        tset = tables(rng, F46.G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel='seven_groups', name=f'g7_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev_rows = {}
    for line in (F43.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['panel'], r['name'])] = r
    assert len(prev_rows) == 1049
    f46 = {r['name']: r for r in json.loads((F46.OUT / 'run.json').read_text())['rows']}
    xs = seven_group_inputs() + F43.inputs()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as out:
        for x in xs:
            raw = x['raw']
            prev = prev_rows.get((x['panel'], x['name']))
            if prev:
                assert prev['sha256'] == x['sha256']
                truth = prev['truth']
            else:
                truth = oracle(R.physical_normalize(raw, Counter()))
                assert truth == f46[x['name']]['truth']
            new = trial(raw, truth, route, cutoff=True)
            step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')),
                        None)
            if prev:
                fallback = prev['fallback']
            else:
                a = trial(raw, truth, U.previous_router, cutoff=True)
                b = trial(raw, truth, bridge_portfolio, cutoff=True)
                fallback = a['answer'] is not None or b['answer'] is not None
            row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                       new=new['answer'] is not None, new_status=new['status'], new_step=step,
                       new_cpu=round(new['cpu_seconds'], 3), fallback=fallback,
                       kernels=new['work']['split_kernels_solved'],
                       f43_new=prev['new'] if prev else None, f43_step=prev['new_step'] if prev else None,
                       f43_cpu=prev['new_cpu'] if prev else None)
            rows.append(row)
            out.write(json.dumps(row) + '\n')
            out.flush()
    summary = {}
    for panel in sorted({r['panel'] for r in rows}) + ['ALL']:
        g = [r for r in rows if panel in ('ALL', r['panel'])]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            s[f'{v}|inputs'] += 1
            s[f'{v}|decided'] += r['new']
            s[f'{v}|direct_only'] += r['new'] and not r['fallback']
            s[f'{v}|fallback_only'] += r['fallback'] and not r['new']
            s[f'{v}|overlap'] += r['new'] and r['fallback']
            s[f'{v}|unknown'] += not (r['new'] or r['fallback'])
            s[f'step|{r["new_step"]}'] += 1 if r['new'] else 0
            s['gained_vs_f43'] += r['f43_new'] is False and r['new']
            s['lost_vs_f43'] += r['f43_new'] is True and not r['new']
            s['step_changed_vs_f43'] += r['f43_new'] is True and r['new'] and r['f43_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        dec = [r['new_cpu'] for r in g if r['new']]
        s['new_cpu_max_decided'] = max(dec) if dec else None
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        both = [r for r in g if r['new'] and r['f43_new']]
        if both:
            s['cpu_f43_on_common'] = round(sum(r['f43_cpu'] for r in both), 2)
            s['cpu_f50_on_common'] = round(sum(r['new_cpu'] for r in both), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(panel=r['panel'], name=r['name'], f43=r['f43_new'], f50=r['new'], f43_step=r['f43_step'],
                    f50_step=r['new_step'])
               for r in rows if r['f43_new'] is not None and (r['f43_new'] != r['new'] or
                                                             (r['new'] and r['f43_step'] != r['new_step']))]
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, changed_vs_f43=changed), indent=1))
    print(json.dumps(dict(summary=summary, changed_vs_f43=changed), indent=1))


if __name__ == '__main__':
    main()
