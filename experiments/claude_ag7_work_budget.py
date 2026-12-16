"""AG7: AC16's ordered partition with deterministic work-unit budgets for the membership predicates, compared with the
present CPU-cutoff definition (5 s per predicate, AG2's ledger semantics) under two load conditions.

Work unit: one LINE event of sys.monitoring -- one executed source line of Python code, counted in every frame the
predicate runs (its own code and every Python function it calls). A predicate's attempt has budget B = 300,000,000
units (fixed before the panel from a calibration on AG2's development chains, where the predicates execute 24-78 M
units per uninstrumented CPU second -- so B is roughly AC16's 5 s cutoff; counting costs 4-12x CPU): the counter
callback raises Exhausted when it passes B, after switching the events off.
Termination (proved, not measured): the predicates call only Python code and C builtins on finite data (list / dict /
set operations, sorting, regex on bounded bytes); each builtin call terminates. A non-terminating attempt would have to
execute infinitely many Python lines, so the counter passes B after finitely many steps and Exhausted ends the attempt.
Every attempt therefore ends with accept / decline / exhausted / error after at most B units -- independently of CPU
speed or load, and the outcome is a function of the input bytes (the predicates use no clocks or unseeded randomness).
Panel (194 sources): AC16's 76 chain sources (AB3's 36 signed adders, AC4's 40 development chains), the 68 W6 sources
whose C4 or C5 test took >= 0.1 s in AC16, and 50 further W6 sources (seed 'ag7:w6'). Every membership test C0-C6 is
run in AC16's order under each definition:
  cpu     AG2's slice at 5 s CPU (accept / decline / cap / error)
  work    the work budget B (accept / decline / exhausted / error), units and CPU recorded
and the first non-declining test assigns the cell (a cap / exhausted first test -> 'unknown'); the assigned cell is
decided (AC16.decide, 10 s CPU) and checked on the source. Load conditions: 'as is', and 'loaded' (six CPU-bound
burner processes started before the pass, stopped after). Reported: per definition and condition, cells, unresolved
memberships, first-match changes between conditions and between definitions, checked decisions, and the units / CPU
spent on every exhausted or capped attempt.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ag7_work_budget W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task AG7.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/ag7-work-budget')
B = 300_000_000
TOOL = 4


class Exhausted(Exception):
    pass


def work_slice(fn, budget=B):
    M = sys.monitoring
    n = [0]

    def cb(code, line):
        n[0] += 1
        if n[0] > budget:
            M.set_events(TOOL, 0)
            raise Exhausted
    try:
        M.use_tool_id(TOOL, 'ag7')
    except ValueError:
        pass
    M.register_callback(TOOL, M.events.LINE, cb)
    t0 = time.process_time()
    M.set_events(TOOL, M.events.LINE)
    try:
        v = fn()
        M.set_events(TOOL, 0)
        st = 'accept' if v is not None and v is not False else 'decline'
    except Exhausted:
        st, v = 'exhausted', None
    except Exception as e:
        M.set_events(TOOL, 0)
        st, v = f'error {type(e).__name__}', None
    M.set_events(TOOL, 0)
    return st, v, n[0], round(time.process_time() - t0, 3)


def one(item):
    sid, hexraw, truth, mode = item
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac16_ordered_cells as AC16
    import experiments.claude_ag2_cap_ledger as AG2
    import verify_model as VM
    raw = bytes.fromhex(hexraw)
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    T = AC16.tests(cnf, raw)
    row = dict(id=sid, truth=truth, mode=mode, member={}, units={}, cpu={})
    recs = {}
    for c in AC16.CELLS:
        if mode == 'cpu':
            st, v, cpu = AG2.slice(T[c], 5.0)
            units = None
        else:
            st, v, units, cpu = work_slice(T[c])
        row['member'][c], row['units'][c], row['cpu'][c] = st, units, cpu
        if st == 'accept':
            recs[c] = v
    first = next((c for c in AC16.CELLS if row['member'][c] != 'decline'), 'C7')
    row['cell'] = first if first == 'C7' or row['member'][first] == 'accept' else 'unknown'
    if row['cell'] in ('C0', 'C1', 'C2', 'C3', 'C4', 'C5'):
        st, v, cpu = AG2.slice(lambda: AC16.decide(row['cell'], recs[row['cell']], cnf, raw), 10.0)
        row['decision'] = ('accept' if v[1] else 'verification_failure') if st == 'accept' else st
        row['verdict'] = v[0] if st == 'accept' else None
    return row


def items(w6):
    import experiments.claude_ac16_ordered_cells as AC16
    hist = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')}
    out = []
    for sid, path, hexraw, truth in AC16.items(w6):
        h = hist[sid]
        if not sid.startswith('w6:'):
            out.append((sid, hexraw, truth, 'chain'))
        elif max(h['mcpu']['C4'], h['mcpu']['C5']) >= 0.1:
            out.append((sid, Path(path).read_bytes().hex(), truth, 'costly'))
    rest = [(sid, path, truth) for sid, path, hexraw, truth in AC16.items(w6) if sid.startswith('w6:') and sid not in {o[0] for o in out}]
    for sid, path, truth in random.Random('ag7:w6').sample(rest, 50):
        out.append((sid, Path(path).read_bytes().hex(), truth, 'random'))
    return out


def burners(k):
    code = 'x=0\nwhile True:\n    x+=1\n'
    return [subprocess.Popen([sys.executable, '-c', code]) for _ in range(k)]


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    its = items(w6)
    role = {sid: r for sid, _, _, r in its}
    runs = {}
    for cond in ('as_is', 'loaded'):
        procs = burners(6) if cond == 'loaded' else []
        time.sleep(2) if procs else None
        load = os.getloadavg()
        try:
            for mode in ('cpu', 'work'):
                with Pool(3, maxtasksperchild=1) as pool:
                    rows = pool.map(one, [(sid, hx, t, mode) for sid, hx, t, _ in its])
                for r in rows:
                    r['role'], r['condition'] = role[r['id']], cond
                runs[(cond, mode)] = rows
                print(cond, mode, 'done', flush=True)
        finally:
            for p in procs:
                p.kill()
        runs[(cond, 'load')] = [load, os.getloadavg()]
    def by(rows):
        return {r['id']: r for r in rows}
    unres = lambda rows: sum(1 for r in rows for v in r['member'].values() if v in ('cap', 'exhausted') or v.startswith('error'))
    summ = {}
    for cond in ('as_is', 'loaded'):
        for mode in ('cpu', 'work'):
            rows = runs[(cond, mode)]
            from collections import Counter
            summ[f'{cond}/{mode}'] = dict(cells=dict(Counter(r['cell'] for r in rows)), unresolved_memberships=unres(rows),
                                          checked_decisions=sum(r.get('decision') == 'accept' for r in rows),
                                          verification_failures=sum(r.get('decision') == 'verification_failure' for r in rows),
                                          exhausted_cost=[(r['id'], c, r['units'][c], r['cpu'][c]) for r in rows for c, v in r['member'].items() if v in ('cap', 'exhausted')],
                                          load=runs[(cond, 'load')])
    cmp = {}
    for mode in ('cpu', 'work'):
        a, b = by(runs[('as_is', mode)]), by(runs[('loaded', mode)])
        cmp[f'{mode}: as_is vs loaded'] = dict(cell_changes=[(i, a[i]['cell'], b[i]['cell']) for i in a if a[i]['cell'] != b[i]['cell']],
                                              membership_changes=sum(1 for i in a for c in a[i]['member'] if a[i]['member'][c] != b[i]['member'][c]),
                                              unit_counts_identical=all(a[i]['units'] == b[i]['units'] for i in a) if mode == 'work' else None)
    for cond in ('as_is', 'loaded'):
        a, b = by(runs[(cond, 'cpu')]), by(runs[(cond, 'work')])
        cmp[f'{cond}: cpu vs work'] = dict(cell_changes=[(i, a[i]['cell'], b[i]['cell']) for i in a if a[i]['cell'] != b[i]['cell']])
    rows_all = [r for k, v in runs.items() if k[1] != 'load' for r in v]
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows_all))
    (OUT / 'run.json').write_text(json.dumps(dict(budget_units=B, sources=len(its), roles=dict(__import__('collections').Counter(role.values())),
                                                  summary=summ, comparisons=cmp), indent=1))
    print(json.dumps(cmp, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
