"""F98: deduplicated assembly inside the split (F92 + F97's lever 2).

F92's step with one change: the assembled strong clause list is collected
in an insertion-ordered set (dict), so duplicate table clauses (about 90 %,
F97) are never passed to physical_normalize. F97: the normalized kernels
are identical on 3,911 / 3,911. Everything else (one probe pass, pruning,
class collapse, cap after reduction, the later layers and the selector) is
F92's; the step is F92.build() with its _f92_unsat replaced.
Checks: F96's three hard family-2 inputs (cap 4,096, 60 s); F76's 18 g = 10
and F80's 14 family-2 UNSAT (cap 1,024, 10 s); F75's 1,169: 0 lost, 0 step
changes. Verdicts checked by trial().

Run from the repository root: python3 -m experiments.claude_f98_dedup_split
Written by Opus (Claude Opus 5.5) for todo.md task F98.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f16_union as F16
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f70_state_search as F70
import experiments.claude_f72_kernel_memo as F72
import experiments.claude_f92_assembled_split as F92
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE, forced_complete

OUT = Path('experiments/results/claude-f98-dedup-split')


def dedup_unsat(cnf, combo, port_type, ports, work):
    out = F92.STATE.get('probe')
    if out is None:
        return F16.strong_unsat(cnf, ports, work)
    _, _, val, blocks = out
    strong = {}
    for active, enabled in blocks:
        if active:
            vals = [val[(port_type[s][0], combo[port_type[s][0]]) if s in port_type else (None, None)][s]
                    for s in enabled]
            eligible = [d for d, x in vals if not x]
            if all(eligible):
                strong[tuple(eligible)] = None
    strong = R.physical_normalize(list(strong), work)
    with X.patched():
        R.complete_template = forced_complete
        FORCE['ports'] = ports
        while True:
            c2 = R.discover(strong, work, completion=True)
            if c2 is None:
                break
            strong = R.replay(strong, c2, work, completion=True).strong
        answer, _ = R.selector_route(strong, work, conflicts=True)
    work['split_kernels_solved'] += 1
    work['f92_assembled'] += 1
    return answer is False


DEDUP_GROUPS_STEP = F92.build()
DEDUP_GROUPS_STEP.__kwdefaults__['_f92_unsat'] = dedup_unsat


def dedup_step(raw, work):
    F92.STATE.clear()
    try:
        with F42.both_sides():
            return DEDUP_GROUPS_STEP(raw, work)
    finally:
        F92.STATE.clear()


def route_at(cap):
    return F72.with_memo(F70.route_with(dedup_step, cap))


route = route_at(1024)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f75_union as F75
    import experiments.claude_f80_second_family as F80
    import experiments.claude_f93_union as F93
    import experiments.measure_cnf_one_type_repair as T
    rows = []
    f80 = {r['name']: r for r in json.loads((F80.OUT / 'run.json').read_text())['rows']}
    hard = ('f2_g7_29', 'f2_g8_19', 'f2_g8_20')
    saved = T.CPU_BUDGET
    T.CPU_BUDGET = 60
    try:
        for x in F80.inputs():
            if x['name'] in hard:
                t = T.trial(x['raw'], False, route_at(4096), cutoff=True)
                rows.append(dict(set='hard_60s', name=x['name'], status=t['status'], cpu=round(t['cpu_seconds'], 3)))
                print(json.dumps(rows[-1]), flush=True)
    finally:
        T.CPU_BUDGET = saved
    for x in F80.inputs():
        if not f80[x['name']]['truth']:
            t = T.trial(x['raw'], False, route, cutoff=True)
            rows.append(dict(set='family2', name=x['name'], status=t['status'], cpu=round(t['cpu_seconds'], 3)))
            print(json.dumps(rows[-1]), flush=True)
    t10 = {f"g10_{r['name'].split('_')[1]}": r['truth']
           for r in json.loads(Path('experiments/results/claude-f76-ten-groups/run.json').read_text())['rows']}
    for x in F93.ten_group_inputs():
        if not t10[x['name']]:
            t = T.trial(x['raw'], False, route, cutoff=True)
            rows.append(dict(set='g10', name=x['name'], status=t['status'], cpu=round(t['cpu_seconds'], 3)))
            print(json.dumps(rows[-1]), flush=True)
    prev = {}
    for line in (F75.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            prev[(r['panel'], r['name'])] = r
    eq = Counter()
    for x in F75.inputs():
        p = prev[(x['panel'], x['name'])]
        t = T.trial(x['raw'], p['truth'], route, cutoff=True)
        step = next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        new = t['answer'] is not None
        eq['lost'] += p['new'] and not new
        eq['gained'] += new and not p['new']
        eq['step_changed'] += p['new'] and new and p['new_step'] != step
        eq['inputs'] += 1
        eq['max_cpu_decided'] = max(eq['max_cpu_decided'], round(t['cpu_seconds'], 3) if new else 0)
    summary = {s: dict(inputs=sum(r['set'] == s for r in rows), decided=sum(r['set'] == s and r['status'] == 'decided' for r in rows),
                       max_cpu_decided=max((r['cpu'] for r in rows if r['set'] == s and r['status'] == 'decided'), default=None))
               for s in ('hard_60s', 'family2', 'g10')}
    summary['f75'] = dict(eq)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
