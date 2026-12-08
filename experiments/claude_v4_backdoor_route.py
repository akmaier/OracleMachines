"""V4: recover a non-selector decision under the common budget -- F106 plus a depth-2 weak backdoor.

Candidate route (the cheapest justified one from R3/F8): R3's weak_sat arm, a
depth-2 search with R3's frozen occurrence ordering and unit propagation,
stopping at the first leaf whose residual is SAT by a polynomial terminal.
It can only decide SAT. Two terminals:
  * horn_krom -- R3's terminal (each component Horn or Krom);
  * rhorn     -- F8's terminal (each component Krom or renamable Horn).
Composite route: F106's frozen route first; only if it declines, the
backdoor search runs inside the same trial() with the same 10 CPU-second
ITIMER_PROF budget, so recognition, failed branches and lifting (model
default-false completion, checked by trial() on every original clause) are
all charged. Inputs F106 decides return before the new stage can run.

Panels:
  * R3's two model witnesses (archive 978 and 1447): their R3 / F8 models are
    re-derived and checked on the ORIGINAL clauses (not the normalized form);
  * every F106 input whose F106 route does not decide (status declined or
    budget, per F106's run.jsonl): composite in both arms;
  * a regression sample of 100 F106-decided inputs (seed 20261208): composite
    must return the same verdict and step.
Comparison with F106's union (direct or fallback): new-only, old-only,
overlap, unknown, and the CPU charged per gain.

Run from the repository root: python3 -m experiments.claude_v4_backdoor_route
Written by Opus (Claude Opus 5.5) for todo.md task V4.
"""
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import random
import time

import experiments.claude_f106_union as F106
import experiments.claude_f8_renamable_horn as F8
import experiments.claude_r3_backdoor_depth_two as M
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v4-backdoor-route')


@contextmanager
def terminal(arm):
    saved = M.terminal
    M.terminal = F8.terminal if arm == 'rhorn' else saved
    try:
        yield
    finally:
        M.terminal = saved


def composite(arm):
    def route(raw, work):
        answer, model = F106.route(raw, work)
        if answer is not None:
            return answer, model
        t0 = time.process_time()
        cnf = R.physical_normalize(raw, Counter())
        F = M.Formula(cnf)
        meter = Counter()
        with terminal(arm):
            try:
                verdict, ev = M.search(F, 2, True, t0 + 10.0, meter, weak=True)
            finally:
                work['v4_backdoor_cpu'] += time.process_time() - t0
                work['v4_leaves'] += meter['leaves']
        if verdict != 'sat':
            work['v4_declined'] += 1
            return None, None
        work['step_v4_weak_backdoor'] += 1
        model = {abs(l): ev.get(abs(l), False) for c in raw for l in c}
        return True, model
    return route


def step_of(t):
    return next((k[5:] for k in t['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(witnesses=[])
    # 1. R3's two model witnesses on the original clauses.
    loaded = {i: raw for _, i, sat, raw in M.load_inputs()}
    for i in (978, 1447):
        raw = loaded[i]
        for arm in ('horn_krom', 'rhorn'):
            F = M.Formula(R.physical_normalize(raw, Counter()))
            with terminal(arm):
                verdict, ev = M.search(F, 2, True, time.process_time() + 10.0, Counter(), weak=True)
            model = {abs(l): ev.get(abs(l), False) for c in raw for l in c} if verdict == 'sat' else None
            ok = model is not None and all(any(model[abs(l)] == (l > 0) for l in c) for c in raw)
            out['witnesses'].append(dict(id=i, arm=arm, verdict=verdict, model_holds_on_original=ok))
            print(json.dumps(out['witnesses'][-1]), flush=True)
    # 2. F106's undecided inputs, and a regression sample of decided ones.
    f106 = {}
    for line in (F106.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            f106[(r['panel'], r['name'])] = r
    xs = F106.inputs()
    undecided = [x for x in xs if not f106[(x['panel'], x['name'])]['new']]
    decided = [x for x in xs if f106[(x['panel'], x['name'])]['new']]
    sample = random.Random(20261208).sample(decided, 100)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for group, items in (('undecided', undecided), ('regression', sample)):
            for x in items:
                old = f106[(x['panel'], x['name'])]
                row = dict(group=group, panel=x['panel'], name=x['name'], truth=old['truth'],
                           f106=old['new'], f106_status=old['new_status'], f106_step=old['new_step'],
                           fallback=old['fallback'])
                for arm in ('horn_krom', 'rhorn'):
                    t = trial(x['raw'], old['truth'], composite(arm), cutoff=True)
                    row[arm] = t['answer'] is not None
                    row[f'{arm}_status'] = t['status']
                    row[f'{arm}_step'] = step_of(t)
                    row[f'{arm}_cpu'] = round(t['cpu_seconds'], 3)
                    row[f'{arm}_backdoor_cpu'] = round(t['work']['v4_backdoor_cpu'], 3)
                    row[f'{arm}_leaves'] = t['work']['v4_leaves']
                rows.append(row)
                log.write(json.dumps(row) + '\n')
                log.flush()
                print(json.dumps(row), flush=True)
    summary = {}
    for arm in ('horn_krom', 'rhorn'):
        s = Counter()
        for r in rows:
            if r['group'] == 'regression':
                s['regression|inputs'] += 1
                s['regression|same_verdict_and_step'] += r[arm] == r['f106'] and r[f'{arm}_step'] == r['f106_step']
                continue
            v = 'SAT' if r['truth'] else 'UNSAT'
            old = r['f106'] or r['fallback']
            gain = r[f'{arm}_step'] == 'v4_weak_backdoor'
            s[f'{v}|undecided_inputs'] += 1
            s[f'{v}|new_only'] += gain and not old
            s[f'{v}|old_only'] += old and not r[arm]
            s[f'{v}|overlap'] += old and r[arm]
            s[f'{v}|unknown'] += not (old or r[arm])
            s['gains'] += gain
            s['lost_vs_f106_direct'] += r['f106'] and not r[arm]
            s['backdoor_cpu_total'] += r[f'{arm}_backdoor_cpu']
            s['backdoor_runs'] += r[f'{arm}_backdoor_cpu'] > 0
            s['budget_stops'] += r[f'{arm}_status'] == 'budget'
            s['max_leaves'] = max(s['max_leaves'], r[f'{arm}_leaves'])
        s['backdoor_cpu_total'] = round(s['backdoor_cpu_total'], 2)
        s['cpu_per_gain'] = round(s['backdoor_cpu_total'] / s['gains'], 2) if s['gains'] else None
        s['gained'] = sorted(r['name'] for r in rows if r['group'] == 'undecided'
                             and r[f'{arm}_step'] == 'v4_weak_backdoor')
        summary[arm] = dict(sorted(s.items()))
    out.update(summary=summary, undecided_inputs=len(undecided), rows=rows)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(dict(witnesses=out['witnesses'], summary=summary), indent=1))


if __name__ == '__main__':
    main()
