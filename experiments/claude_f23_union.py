"""F23: sixth union freeze -- reach the group step before R1's large component solve.

F22 found 27 multi-group budget stops, all inside R1's separator step: the
sources have an articulation point, so U1's 128-variable gate does not apply,
and R1 runs pure-Python dpll_model on a component of > 1,800 variables
(cProfile on g3_11: 9.48 of 10.02 CPU s in separator_route). Alone, the group
step decides every one of F18's 180 inputs.

Frozen dispatch (one shared ten-second CPU budget, first decision wins):
  1. c3_route -> parity_route -> mixed_route (exact)                     [as F22]
  2. if R1 would solve a component of more than 128 variables (the separator
     find_separator picks, largest component after removing it):
       group step (F22: F16 group step under the F21 tie-break), then R1;
     otherwise R1, then the group step                                    [as F22]
     (R1's pair search stays gated at 128 variables, as in U1.)
  3. layer_route(cycle_repair=True)                                       [as F22]
The rule was chosen from F22's evidence: a flat half-budget cap on R1 would
cut 60 multi-group R1 decisions that need 2-9.5 s. Reordering only changes
which certified step answers first; every answer is still checked by trial().
Inputs: F22's 909 (hashes asserted against F22's manifest).
Fallback: F22 recorded status per identical hash.

Run from the repository root:
  python3 -m experiments.claude_f23_union --freeze   (once)
  python3 -m experiments.claude_f23_union
Written by Opus (Claude Opus 5.5) for todo.md task F23.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import networkx as nx

import experiments.claude_f22_union as F22
import experiments.claude_u1_union as U
import experiments.cnf_two_center_router as R
from experiments.claude_b1_separators import primal
from experiments.claude_f3_mixed_groups import mixed_route
from experiments.claude_r1_separator_clauses import find_separator, separator_route
from experiments.claude_r2_safe_entry import c3_route
from experiments.claude_r6_parity_bits import parity_route
from experiments.claude_selector_conflicts import normalize
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-f23-union')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = F22.ROUTE_FILES + ['experiments/claude_f23_union.py']
COMPONENT_LIMIT = 128


def largest_component(g):
    """Size of the largest component R1 would solve, or 0 if R1 is gated or finds no separator."""
    arts = sorted(nx.articulation_points(g))
    if not arts:
        return 0
    sep = set(find_separator(g))
    return max((len(c) for c in nx.connected_components(g.subgraph(v for v in g if v not in sep))), default=0)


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
    groups_first = not gated and largest_component(g) > COMPONENT_LIMIT
    work['groups_first'] += groups_first

    def separator():
        answer, reason, info = (None, 'gated', None) if gated else separator_route(raw, Counter())
        if answer is not None:
            work['step_r1_separator'] += 1
            return answer, U.with_all_vars(raw, info['model']) if answer else None
        return None, None

    def groups():
        answer, model = F22.groups_step(raw, work)
        if answer is not None:
            work['step_f16_split' if work['split_refuted'] else 'step_f7_states'] += 1
        return answer, model

    for step_fn in ((groups, separator) if groups_first else (separator, groups)):
        answer, model = step_fn()
        if answer is not None:
            return answer, model
    answer, model = R.layer_route(raw, work, cycle_repair=True)
    if answer is not None:
        work['step_cycle_repair_router'] += 1
    return answer, model


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], clauses=len(x['raw'])) for x in F22.inputs()]
    f22 = json.loads(F22.MANIFEST.read_text())['inputs']
    assert [(r['name'], r['sha256']) for r in rows] == [(r['name'], r['sha256']) for r in f22]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10,
                                        dispatch='F22 dispatch; group step before R1 when R1 would solve a '
                                                 f'component of more than {COMPONENT_LIMIT} variables',
                                        fallback='F22 recorded status per hash',
                                        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
                                        inputs=rows), indent=1))
    print(f'froze {len(rows)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = F22.inputs()
    assert [(x['panel'], x['name'], x['sha256']) for x in xs] == \
        [(r['panel'], r['name'], r['sha256']) for r in man['inputs']]
    prev_rows = {}
    for line in (F22.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev_rows[(r['name'], r['sha256'])] = r
    rows = []
    for x in xs:
        prev = prev_rows[(x['name'], x['sha256'])]
        new = trial(x['raw'], prev['truth'], new_route, cutoff=True)
        step = next((k[5:] for k in new['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        row = dict(panel=x['panel'], name=x['name'], sha256=x['sha256'], truth=prev['truth'],
                   new=new['answer'] is not None, new_status=new['status'], new_step=step,
                   new_cpu=round(new['cpu_seconds'], 3), fallback=prev['fallback'],
                   groups_first=new['work']['groups_first'] > 0, f22_new=prev['new'], f22_step=prev['new_step'])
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
            s['gained_vs_f22'] += not r['f22_new'] and r['new']
            s['lost_vs_f22'] += r['f22_new'] and not r['new']
            s['new_budget_stops'] += r['new_status'] == 'budget'
            s['groups_first_inputs'] += r['groups_first']
        s['new_cpu_max'] = max(r['new_cpu'] for r in g)
        s['new_cpu_total'] = round(sum(r['new_cpu'] for r in g), 2)
        summary[panel] = dict(sorted(s.items()))
    changed = [dict(name=r['name'], f22=r['f22_new'], f23=r['new'], f22_step=r['f22_step'], f23_step=r['new_step'])
               for r in rows if r['f22_new'] != r['new']]
    print(json.dumps(dict(summary=summary, changed_vs_f22=changed, rows=rows), indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
