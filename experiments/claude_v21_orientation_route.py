"""V21: orientation leaves as a proof-producing UNSAT step in front of F114's route.

orientation_step(raw):
  1. recover F17's clash groups (F67.C17_groups_and_covers under F42's rule);
     no groups -> decline;
  2. build V15's orientation-split RUP proof with V18's fast engine (leaves
     not UP-refuted are closed by one group's cover split; if a leaf cannot be
     closed -> decline);
  3. check the proof with V18's watched-literal checker on the original
     (normalized) clauses; accepted -> UNSAT.
Composite route: orientation_step, then F114's frozen route in the rest of
the same 10 CPU-second trial() budget. trial() checks every verdict.
Panels: all 1,489 F114 inputs (gains / losses / step changes against F114's
run, cost of the step on inputs where it declines), and V13's 248.

Run from the repository root: python3 -m experiments.claude_v21_orientation_route
Written by Opus (Claude Opus 5.5) for todo.md task V21.
"""
from collections import Counter
import json
from pathlib import Path
import time

import experiments.claude_f114_union as F114
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_v13_tuned_panel as V13
import experiments.claude_v15_pr_export as V15
import experiments.claude_v18_fast_rup as V18
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v21-orientation-route')


def orientation_step(raw, work):
    t0 = time.process_time()
    try:
        cnf = R.physical_normalize(raw, Counter())
        try:
            with F42.both_sides():
                groups = F67.C17_groups_and_covers(cnf)['groups']
                covs = F67.structure(cnf)[2]
        except Exception:
            work['v21_decline_no_groups'] += 1
            return None, None
        if not groups:
            work['v21_decline_no_groups'] += 1
            return None, None
        plus = [sorted({p for pr in g for p in pr['plus']}) for g in groups]
        minus = [sorted({m for pr in g for m in pr['minus']}) for g in groups]
        proof, bad = V18.build_fast(cnf, plus, minus, covs)
        if proof is None:
            work['v21_decline_leaf'] += 1
            return None, None
        ok, _ = V18.check([tuple(c) for c in cnf], proof)
        if not ok:
            work['v21_decline_check'] += 1
            return None, None
        work['v21_lines'] += len(proof)
        work['step_v21_orientation'] += 1
        return False, None
    finally:
        work['v21_cpu'] += time.process_time() - t0


def composite(raw, work):
    a, m = orientation_step(raw, work)
    if a is not None:
        return a, m
    return F114.route(raw, work)


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f114 = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f114[(r['panel'], r['name'])] = r
    items = [(x, f114[(x['panel'], x['name'])]['truth'], f114[(x['panel'], x['name'])]['new'],
              f114[(x['panel'], x['name'])]['new_step'], 'f114') for x in F114.inputs()]
    v13 = {r['name']: r for r in json.loads((V13.OUT / 'run.json').read_text())['rows']}
    items += [(dict(panel=f'v13_{x["family"]}', name=x['name'], raw=x['raw']), v13[x['name']]['truth'],
               v13[x['name']]['decided'], v13[x['name']]['step'], 'v13') for x in V13.inputs()[0]]
    s, rows = Counter(), []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x, truth, old, old_step, grp in items:
            t = trial([tuple(c) for c in x['raw']], truth, composite, cutoff=True)
            new, step = t['answer'] is not None, step_of(t)
            row = dict(group=grp, panel=x['panel'], name=x['name'], truth=truth, old=old, old_step=old_step,
                       new=new, step=step, status=t['status'], cpu=round(t['cpu_seconds'], 3),
                       v21_cpu=round(t['work']['v21_cpu'], 3), lines=t['work']['v21_lines'],
                       decline={k[12:]: v for k, v in t['work'].items() if k.startswith('v21_decline')})
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
            v = 'SAT' if truth else 'UNSAT'
            s[f'{grp}|inputs'] += 1
            s[f'{grp}|{v}|decided'] += new
            s[f'{grp}|gained'] += new and not old
            s[f'{grp}|lost'] += old and not new
            s[f'{grp}|step_changed'] += new and old and step != old_step
            s[f'{grp}|v21_decided'] += step == 'v21_orientation'
            s[f'{grp}|v21_cpu_on_declines'] += row['v21_cpu'] if step != 'v21_orientation' else 0
    for grp in ('f114', 'v13'):
        s[f'{grp}|v21_cpu_on_declines'] = round(s[f'{grp}|v21_cpu_on_declines'], 1)
        g = [r for r in rows if r['group'] == grp and r['step'] == 'v21_orientation']
        s[f'{grp}|v21_max_cpu'] = max((r['cpu'] for r in g), default=None)
    out = dict(summary=dict(sorted(s.items())),
               changed=[r for r in rows if r['new'] != r['old']])
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out['summary'], indent=1))


if __name__ == '__main__':
    main()
