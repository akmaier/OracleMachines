"""F4: second union freeze -- F3's exact mixed-group route and F1's oriented cover in the dispatcher.

Frozen dispatch of the NEW arm (one shared ten-second CPU budget, first decision wins):
  1. R2 c3_route; on `complementary_side` -> R6 parity_route; if that declines
     with `mixed_group` -> F3 mixed_route (EXACT arm only, no greedy decisions);
  2. R1 separator_route (pair search only <= 128 variables, as in U1);
  3. F1 oriented cover: recover classes (one group, pinned premise), choose the
     oriented-admissible minimum cover, force it through the certified repair
     path and let the ROUTER decide the kernels and lift
     (layer_route(completion=True) under forced_complete; no Z3 on the path);
  4. layer_route(cycle_repair=True) as in U1.
Inputs: U1's 685 (identical hashes, asserted against U1's manifest) plus the R4
coupled guards at k = 3 (plain and swap, SAT and UNSAT, canonical + 612383).
Fallback: U1's recorded fallback status per hash (identical inputs, identical
fallback code); fresh fallback runs only for the 8 new inputs.
Reported: the U1 table recomputed, and per input the change against U1 (gained,
lost) on identical hashes.

Run from the repository root:
  python3 -m experiments.claude_f4_union --freeze   (once)
  python3 -m experiments.claude_f4_union
Written by Opus (Claude Opus 5.5) for todo.md task F4.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import tracemalloc

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_repair_compose as X
import experiments.claude_u1_union as U
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_b1_separators import primal
from experiments.claude_f1_oriented_cover import choose, structure
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_r1_separator_clauses import separator_route
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r4_coupled_guards import coupled
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import CUBE, oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f4-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = U.ROUTE_FILES + ['experiments/claude_f4_union.py', 'experiments/claude_f1_oriented_cover.py',
                               'experiments/claude_f3_mixed_groups.py', 'experiments/claude_a1_repair_verdict.py',
                               'experiments/claude_repair_compose.py']


def inputs():
    xs = U.inputs()
    for sname, seed in (('sat', []), ('unsat', CUBE)):
        for swap in (False, True):
            raw = coupled(seed, 3, swap)
            for shuffle in (None, U.HELD):
                x = dict(panel='repair', name=f'coupled_k3_{"swap" if swap else "plain"}_{sname}_{shuffle}',
                         raw=[tuple(c) for c in presentation(raw, shuffle)[0]])
                x['sha256'] = source_hash(R.physical_normalize(x['raw'], Counter()))
                xs.append(x)
    return xs


def oriented_step(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    st = structure(cnf)
    if not isinstance(st, dict):
        return None, None
    pick = choose(st, work)
    if pick is None:
        return None, None
    _, cover = pick
    FORCE['ports'] = {p for t in cover for p in st['classes'][t]}
    with X.patched():
        R.complete_template = forced_complete
        return R.layer_route(raw, work, completion=True)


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
    answer, model = oriented_step(raw, work)
    if answer is not None:
        work['step_f1_oriented'] += 1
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
                                                  'F1 oriented cover -> forced repair -> layer_route(completion)',
                                                  'layer_route(cycle_repair=True)'],
                                        fallback='U1 recorded status per hash; fresh for new inputs',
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
    u1 = {}
    for line in Path('experiments/results/claude-u1-union/run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            u1[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = u1.get((x['name'], x['sha256']))
        cnf = R.physical_normalize(raw, Counter())
        truth = prev['truth'] if prev else oracle(cnf)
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
                   u1_new=prev['new'] if prev else None)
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
            s['gained_vs_u1'] += r['u1_new'] is False and r['new']
            s['lost_vs_u1'] += r['u1_new'] is True and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        peaks = [r['new_peak_bytes'] for r in g if r['new_peak_bytes']]
        s['new_peak_bytes_max'] = max(peaks) if peaks else 0
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], u1=r['u1_new'], f4=r['new'], step=r['new_step']) for r in rows
               if r['u1_new'] is not None and r['u1_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_u1=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
