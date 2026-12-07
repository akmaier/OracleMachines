"""F16: clash-certified cover split as a dispatcher UNSAT step (fourth freeze).

Frozen dispatch of the NEW arm (one shared ten-second CPU budget, first decision wins):
  1. c3_route -> parity_route -> mixed_route (exact)                     [as F11]
  2. separator_route (pair search only <= 128 variables)                 [as F11]
  3. groups: capture every group (F7); if a joint state exists -> force it and
     let the router decide (F7 state arm). If NO joint state exists:
       * pairwise-clash check on every group (F15; else skip);
       * every joint choice of inclusion-minimal covers (product capped at 64)
         is forced through the certified repair path and its STRONG kernel is
         decided by the router's own terminal (recursive discovery, then
         selector_route) -- no Z3;
       * all strong kernels UNSAT -> source UNSAT (F13 lemma under SOE, which
         the clash certificate implies).
  4. layer_route(cycle_repair=True)                                       [as F11]
Inputs: F11's 697 (hashes asserted against F11's manifest) plus F7's 32
two-group UNSAT sources (coupled_free with two cross tables).
Fallback: F11 recorded status per identical hash; fresh for the 32 new inputs.

Run from the repository root:
  python3 -m experiments.claude_f16_union --freeze   (once)
  python3 -m experiments.claude_f16_union
Written by Opus (Claude Opus 5.5) for todo.md task F16.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import sys
import time
import tracemalloc

import networkx as nx

import experiments.cnf_two_center_router as R
import experiments.claude_f11_union as F11
import experiments.claude_repair_compose as X
import experiments.claude_u1_union as U
from experiments.claude_a1_repair_verdict import FORCE, forced_complete
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_b1_separators import primal
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_f7_two_groups import bases, capture_all, group_structure, kept_ok
from experiments.claude_f15_pairwise_clash import clash_certificate
from experiments.claude_r1_separator_clauses import separator_route
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r4_coupled_guards import add_table
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize
from experiments.cnf_block_forest_join import bridge_portfolio
from experiments.measure_cnf_one_bit_bounds import oracle, presentation, source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f16-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F11.ROUTE_FILES + ['experiments/claude_f16_union.py', 'experiments/claude_f15_pairwise_clash.py']
SPLIT_CAP = 64


def inputs():
    xs = F11.inputs()
    names = ['a0', 'a1', 'N', 'P']
    kinds = [(x, y) for x in names for y in names]
    raw0, pa, pb = bases()['coupled_free']
    for tset in combinations(kinds, 2):
        raw = list(raw0)
        for x, y in tset:
            raw = add_table(raw, [pa[x], pb[y], pb[y]])
        for shuffle in (None, U.HELD):
            src = [tuple(c) for c in presentation(raw, shuffle)[0]]
            cnf = R.physical_normalize(src, Counter())
            if oracle(cnf):
                continue
            xs.append(dict(panel='two_group_unsat', name=f'cf_{"_".join(a + b for a, b in tset)}_{shuffle}',
                           raw=src, sha256=source_hash(cnf)))
    return xs


def strong_unsat(cnf, cover_ports, work):
    """Router-terminal verdict on the strong kernel of a forced cover: True iff proved UNSAT."""
    FORCE['ports'] = cover_ports
    with X.patched():
        R.complete_template = forced_complete
        cert = R.discover(cnf, work, completion=True)
        if cert is None:
            return False
        layer = R.replay(cnf, cert, work, completion=True)
        strong = layer.strong
        while True:
            c2 = R.discover(strong, work, completion=True)
            if c2 is None:
                break
            strong = R.replay(strong, c2, work, completion=True).strong
        answer, _ = R.selector_route(strong, work, conflicts=True)
    work['split_kernels_solved'] += 1
    return answer is False


def groups_step(raw, work):
    cnf = R.physical_normalize(raw, Counter())
    groups, cert = capture_all(cnf)
    if cert is None or not groups:
        return None, None
    sts = [group_structure(c, a) for c, a, _ in groups]
    if any(s is None for s in sts):
        return None, None
    port_type = {p: (gi, t) for gi, st in enumerate(sts) for t, ps in st['classes'].items() for p in ps}
    tables = [set(en) for act, en in cert['blocks'] if act]
    intra, cross = {gi: [] for gi in range(len(sts))}, []
    for t in tables:
        gs = {port_type[p][0] for p in t if p in port_type}
        if any(p not in port_type for p in t):
            continue
        (intra[next(iter(gs))] if len(gs) == 1 else cross).append(t)
    covers = [[set(c) for c in minimal_covers(st['adj'])] or [set()] for st in sts]
    states = [[(o, X_) for o in '+-' for X_ in covers[gi]
               if all(kept_ok(st, port_type, gi, o, X_, t) for t in intra[gi])] for gi, st in enumerate(sts)]
    for combo in product(*states):
        if all(any(kept_ok(sts[gi], port_type, gi, o, X_, t) for gi, (o, X_) in enumerate(combo)) for t in cross):
            FORCE['ports'] = {p for gi, (o, X_) in enumerate(combo) for t in X_ for p in sts[gi]['classes'][t]}
            work['step_detail_joint_state'] += 1
            with X.patched():
                R.complete_template = forced_complete
                return R.layer_route(raw, work, completion=True)
    # No joint state: clash-certified split over all joint minimal covers.
    if not all(clash_certificate(c, a)[0] for c, a, _ in groups):
        work['split_no_clash'] += 1
        return None, None
    joint = list(product(*covers))
    if len(joint) > SPLIT_CAP:
        work['split_over_cap'] += 1
        return None, None
    for combo in joint:
        ports = {p for gi, X_ in enumerate(combo) for t in X_ for p in sts[gi]['classes'][t]}
        if not strong_unsat(cnf, ports, work):
            return None, None
    work['split_refuted'] += 1
    return False, None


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
    answer, model = groups_step(raw, work)
    if answer is not None:
        work['step_f16_split' if work['split_refuted'] else 'step_f7_states'] += 1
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
                                                  'groups: joint state -> forced repair -> router; else '
                                                  'clash-certified split, router terminal per strong kernel',
                                                  'layer_route(cycle_repair=True)'],
                                        fallback='F11 recorded status per hash; fresh for new inputs',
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
    prev_rows = {}
    for line in Path('experiments/results/claude-f11-union/run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        raw = x['raw']
        prev = prev_rows.get((x['name'], x['sha256']))
        truth = prev['truth'] if prev else oracle(R.physical_normalize(raw, Counter()))
        new = trial(raw, truth, new_route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        if prev:
            fallback = prev['fallback']
        else:
            a = trial(raw, truth, U.previous_router, cutoff=True)
            b = trial(raw, truth, bridge_portfolio, cutoff=True)
            fallback = a['answer'] is not None or b['answer'] is not None
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=truth,
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), fallback=fallback,
                   split_kernels=new['work']['split_kernels_solved'],
                   f11_new=prev['new'] if prev else None)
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
            s['gained_vs_f11'] += r['f11_new'] is False and r['new']
            s['lost_vs_f11'] += r['f11_new'] is True and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
            s['split_kernels'] += r['split_kernels']
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f11=r['f11_new'], f16=r['new'], step=r['new_step']) for r in rows
               if r['f11_new'] is not None and r['f11_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_f11=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
