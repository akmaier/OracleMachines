"""F11: third union freeze -- F7's all-group capture and group-state arm replace F4's F1 step.

Frozen dispatch of the NEW arm (one shared ten-second CPU budget, first decision wins):
  1. R2 c3_route -> R6 parity_route -> F3 mixed_route (exact), as in F4;
  2. R1 separator_route (pair search only <= 128 variables), as in U1/F4;
  3. F7 state_route: capture every group, group states = (orientation,
     inclusion-minimal cover) feasible on intra tables, joint search over cross
     tables, forced repair, the ROUTER decides kernels and lifts;
  4. layer_route(cycle_repair=True).
Inputs: F4's 693 (hashes asserted against F4's manifest) plus F7's two
disjoint unions per base (free_free, coupled_free; canonical + 612383).
Fallback: F4/U1 recorded status per identical hash; fresh for the 4 new inputs.

Run from the repository root:
  python3 -m experiments.claude_f11_union --freeze   (once)
  python3 -m experiments.claude_f11_union
Written by Opus (Claude Opus 5.5) for todo.md task F11.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time
import tracemalloc

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_f4_union as F4
import experiments.claude_u1_union as U
from experiments.claude_b1_separators import primal
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_f7_two_groups import bases, state_route
from experiments.claude_r1_separator_clauses import separator_route
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f11-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F4.ROUTE_FILES + ['experiments/claude_f11_union.py', 'experiments/claude_f7_two_groups.py']


def inputs():
    xs = F4.inputs()
    for name, (raw, _, _) in bases().items():
        for shuffle in (None, U.HELD):
            x = dict(panel='repair', name=f'union_{name}_{shuffle}', raw=[tuple(c) for c in presentation(raw, shuffle)[0]])
            x['sha256'] = source_hash(R.physical_normalize(x['raw'], Counter()))
            xs.append(x)
    return xs


def new_route(raw, work):
    cnf = normalize(raw)
    verdict, reason, cert = c3_route(cnf, work)
    step = 'c3'
    if verdict == 'declined' and reason == 'complementary_side':
        verdict, reason, cert = parity_route(cnf, work)
        step = 'r6_parity'
        if verdict == 'declined' and reason == 'mixed_group':
            verdict, reason, cert = mixed_route(cnf, work)
            step = 'f3_mixed'
    if verdict != 'declined':
        work[f'step_{step}'] += 1
        return (True, U.with_all_vars(raw, cert)) if verdict == 'SAT' else (False, None)
    g = primal(R.physical_normalize(raw, Counter()))
    gated = g.number_of_nodes() > U.SEPARATOR_PAIR_LIMIT and not any(True for _ in nx.articulation_points(g))
    counts = Counter()
    answer, reason, info = (None, 'gated', None) if gated else separator_route(raw, counts)
    if answer is not None:
        work['step_r1_separator'] += 1
        return answer, U.with_all_vars(raw, info['model']) if answer else None
    answer, model = state_route(raw, work)
    if answer is not None:
        work['step_f7_states'] += 1
        return answer, model
    answer, model = R.layer_route(raw, work, cycle_repair=True)
    if answer is not None:
        work['step_cycle_repair_router'] += 1
    return answer, model


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in inputs()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch=['c3_route -> parity_route -> mixed_route (exact)',
                                                  'separator_route (R1), pair search only <= 128 vars',
                                                  'F7 state_route (all groups) -> forced repair -> router',
                                                  'layer_route(cycle_repair=True)'],
                                        fallback='U1/F4 recorded status per hash; fresh for new inputs',
                                        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
                                        inputs=rows), indent=1))
    print(f'froze {len(rows)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    f4 = {}
    for line in Path('experiments/results/claude-f4-union/run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f4[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = f4.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else oracle(R.physical_normalize(raw, Counter()))
        new = trial(raw, truth, new_route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_')), None)
        if prev:
            fallback = prev['fallback']
        else:
            a = trial(raw, truth, U.previous_router, cutoff=True)
            b = trial(raw, truth, bridge_portfolio, cutoff=True)
            fallback = a['answer'] is not None or b['answer'] is not None
        peak = None
        if new['answer'] is not None:
            tracemalloc.start()
            new_route(raw, Counter())
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), new_peak_bytes=peak, fallback=fallback,
                   f4_new=prev['new'] if prev else None)
        rows.append(row)
        print(json.dumps(row), flush=True)
    summary = {}
    for panel in sorted({r['panel'] for r in rows}) + ['ALL']:
        g = [r for r in rows if panel in ('ALL', r['panel'])]
        s = Counter()
        for r in g:
            v = 'SAT' if r['truth'] else 'UNSAT'
            s[f'{v}|inputs'] += 1
            s[f'{v}|direct_only'] += r['new'] and not r['fallback']
            s[f'{v}|fallback_only'] += r['fallback'] and not r['new']
            s[f'{v}|overlap'] += r['new'] and r['fallback']
            s[f'{v}|unknown'] += not (r['new'] or r['fallback'])
            s[f'step|{r["new_step"]}'] += 1 if r['new'] else 0
            s['gained_vs_f4'] += r['f4_new'] is False and r['new']
            s['lost_vs_f4'] += r['f4_new'] is True and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        peaks = [r['new_peak_bytes'] for r in g if r['new_peak_bytes']]
        s['new_peak_bytes_max'] = max(peaks) if peaks else 0
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f4=r['f4_new'], f11=r['new'], step=r['new_step']) for r in rows
               if r['f4_new'] is not None and r['f4_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_f4=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
