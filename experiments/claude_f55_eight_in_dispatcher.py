"""F55: eight groups inside the dispatcher, with F52's per-group memo and split cap 256.

Dispatch: F50's (F42.variant_route with the both-sides rule), with F52's memo
(F47 + F48 scan reuse plus per-group discovery and replay memoization)
active for the whole route and F16.SPLIT_CAP raised to 256. Ten-second CPU
budget unchanged; every verdict checked against the oracle and every model
checked by trial().
Inputs: 40 new g = 8 inputs from F18's base and F30's cross-table generator
(seed 20261216) plus F54's 1,089 (F50's rows: hashes asserted). Fallback:
F50's recorded status per hash; fresh runs for the 40 g = 8.
Compared against F50 per identical hash: gained, lost, step changes.

Run from the repository root: python3 -m experiments.claude_f55_eight_in_dispatcher
Written by Opus (Claude Opus 5.5) for todo.md task F55.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_f52_group_memo as F52
import experiments.claude_f54_union as F54
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_f18_many_groups import base
from experiments.claude_f30_cover_counts import tables
from experiments.claude_r4_coupled_guards import add_table
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f55-eight-in-dispatcher')
CAP = 256
G, SEED, N = 8, 20261216, 40


def route(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = CAP
    try:
        with F52.memo():
            return F42.variant_route(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def eight_group_inputs():
    rng = random.Random(SEED)
    raw0, ports = base(G)
    xs = []
    for n in range(N):
        tset = tables(rng, G)
        raw = list(raw0)
        for i, x, j, y in tset:
            raw = add_table(raw, [ports[i][x], ports[j][y], ports[j][y]])
        raw = [tuple(c) for c in raw]
        xs.append(dict(panel='eight_groups', name=f'g8_{n}', raw=raw,
                       sha256=source_hash(R.physical_normalize(raw, Counter()))))
    return xs


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev_rows = {}
    for line in (F50.OUT / 'run.jsonl').read_text().splitlines():
        r = json.loads(line)
        prev_rows[(r['panel'], r['name'])] = r
    assert len(prev_rows) == 1089
    xs = eight_group_inputs() + F54.inputs()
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
                       f50_new=prev['new'] if prev else None, f50_step=prev['new_step'] if prev else None,
                       f50_cpu=prev['new_cpu'] if prev else None)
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
            s['gained_vs_f50'] += r['f50_new'] is False and r['new']
            s['lost_vs_f50'] += r['f50_new'] is True and not r['new']
            s['step_changed_vs_f50'] += r['f50_new'] is True and r['new'] and r['f50_step'] != r['new_step']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        dec = [r['new_cpu'] for r in g if r['new']]
        s['new_cpu_max_decided'] = max(dec) if dec else None
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        both = [r for r in g if r['new'] and r['f50_new']]
        if both:
            s['cpu_f50_on_common'] = round(sum(r['f50_cpu'] for r in both), 2)
            s['cpu_f55_on_common'] = round(sum(r['new_cpu'] for r in both), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(panel=r['panel'], name=r['name'], f50=r['f50_new'], f55=r['new'], f50_step=r['f50_step'],
                    f55_step=r['new_step'])
               for r in rows if r['f50_new'] is not None and (r['f50_new'] != r['new'] or
                                                             (r['new'] and r['f50_step'] != r['new_step']))]
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, changed_vs_f50=changed), indent=1))
    print(json.dumps(dict(summary=summary, changed_vs_f50=changed), indent=1))


if __name__ == '__main__':
    main()
