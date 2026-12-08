"""V27: checked WalkSAT for the SAT residue, after F114 declines, in the same 10 s budget.

walksat(): incremental WalkSAT (true-literal counts per clause, list of
unsatisfied clauses with positions), noise 0.5, break-count greedy move
otherwise, restart every 10 * n flips, seeded. Runs until a model is found or
the trial() timer fires. SAT only: a model is completed with false and
checked on every original clause by trial(); UNSAT is never claimed.
Composite: F114's route; only if it DECLINES (returns None with budget left)
WalkSAT runs. Inputs decided by F114 return before the new step.
Panels (3 seeds each where the step runs):
  * F114's inputs F114 does not decide (108 presentations; truth from F114);
  * V3's and V13's presentations F114 does not decide;
  * V10's 55 SAT complement members (random 3-CNF, n = 13-20; truth by
    truth table there).
Comparator: F114, and V4's backdoor gains (978, 1447, 1410, pert_202_48_2_0).

Run from the repository root: python3 -m experiments.claude_v27_local_search
Written by Opus (Claude Opus 5.5) for todo.md task V27.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_f114_union as F114
import experiments.claude_v13_tuned_panel as V13
import experiments.claude_v3_transfer_panel as V3
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v27-local-search')
SEED = {'value': 0}


def walksat(clauses, rng, work):
    vs = sorted({abs(l) for c in clauses for l in c})
    n = len(vs)
    occ = {}
    for i, c in enumerate(clauses):
        for l in c:
            occ.setdefault(l, []).append(i)
    while True:
        val = {v: rng.random() < 0.5 for v in vs}
        cnt = [sum(val[abs(l)] == (l > 0) for l in c) for c in clauses]
        unsat = [i for i, k in enumerate(cnt) if k == 0]
        pos = {i: j for j, i in enumerate(unsat)}

        def drop(i):
            j = pos.pop(i)
            last = unsat.pop()
            if last != i:
                unsat[j] = last
                pos[last] = j

        for _ in range(10 * n):
            if not unsat:
                return val
            work['v27_flips'] += 1
            c = clauses[unsat[rng.randrange(len(unsat))]]
            if rng.random() < 0.5:
                l = c[rng.randrange(len(c))]
            else:
                def breaks(l):
                    v = abs(l)
                    false_lit = v if val[v] else -v     # literal that becomes false when v flips
                    return sum(cnt[i] == 1 for i in occ.get(false_lit, ()))
                l = min(c, key=breaks)
            v = abs(l)
            old = v if val[v] else -v
            val[v] = not val[v]
            new = -old
            for i in occ.get(old, ()):
                cnt[i] -= 1
                if cnt[i] == 0:
                    pos[i] = len(unsat)
                    unsat.append(i)
            for i in occ.get(new, ()):
                if cnt[i] == 0:
                    drop(i)
                cnt[i] += 1
        work['v27_restarts'] += 1


def composite(raw, work):
    answer, model = F114.route(raw, work)
    if answer is not None:
        return answer, model
    cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
    if any(len(c) == 0 for c in cnf):
        return None, None
    work['v27_runs'] += 1
    val = walksat(cnf, random.Random(SEED['value']), work)
    work['step_v27_walksat'] += 1
    return True, {abs(l): val.get(abs(l), False) for c in raw for l in c}


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    f114 = {}
    for line in (F114.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f114[(r['panel'], r['name'])] = r
    for x in F114.inputs():
        r = f114[(x['panel'], x['name'])]
        if not r['new']:
            items.append(('f114', x['panel'], x['name'], x['raw'], r['truth'], r['new_status']))
    v3 = {r['name']: r for r in json.loads((V3.OUT / 'run.json').read_text())['rows']}
    for x in V3.inputs()[0]:
        r = v3[x['name']]
        if not r['f114']:
            items.append(('v3', x['family'], x['name'], x['raw'], r['truth'], r['f114_status']))
    v13 = {r['name']: r for r in json.loads((V13.OUT / 'run.json').read_text())['rows']}
    for x in V13.inputs()[0]:
        r = v13[x['name']]
        if not r['decided']:
            items.append(('v13', x['family'], x['name'], x['raw'], r['truth'], r['status']))
    v10 = json.loads(Path('experiments/results/claude-v10-partition/run.json').read_text())['complement']
    for i, r in enumerate(v10):
        if r['truth']:
            items.append(('v10', r.get('sample', 'census'), f'v10_{i}', r['clauses'], True, r['status']))
    rows, s = [], Counter()
    with open(OUT / 'run.jsonl', 'w') as log:
        for grp, panel, name, raw, truth, old_status in items:
            for seed in (0, 1, 2):
                SEED['value'] = seed
                t = trial([tuple(c) for c in raw], truth, composite, cutoff=True)
                row = dict(group=grp, panel=panel, name=name, seed=seed, truth=truth, old_status=old_status,
                           new=t['answer'] is not None, step=step_of(t), status=t['status'],
                           cpu=round(t['cpu_seconds'], 3), flips=t['work']['v27_flips'],
                           ran=t['work']['v27_runs'] > 0)
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    for grp in ('f114', 'v3', 'v13', 'v10'):
        g = [r for r in rows if r['group'] == grp]
        for v in ('SAT', 'UNSAT'):
            gv = [r for r in g if (r['truth'] is True) == (v == 'SAT')]
            names = {r['name'] for r in gv}
            s[f'{grp}|{v}|inputs'] = len(names)
            s[f'{grp}|{v}|gained_all_seeds'] = sum(all(r['new'] for r in gv if r['name'] == n) for n in names)
            s[f'{grp}|{v}|gained_any_seed'] = sum(any(r['new'] for r in gv if r['name'] == n) for n in names)
        s[f'{grp}|declines_to_budget'] = sum(r['old_status'] == 'declined' and r['status'] == 'budget'
                                             for r in g if r['seed'] == 0)
        cpus = [r['cpu'] for r in g if r['new']]
        s[f'{grp}|max_cpu_gain'] = max(cpus) if cpus else None
    (OUT / 'run.json').write_text(json.dumps(dict(summary=dict(s), rows=rows), indent=1))
    print(json.dumps(dict(s), indent=1))


if __name__ == '__main__':
    main()
