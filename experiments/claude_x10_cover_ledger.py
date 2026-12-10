"""X10: finite-cover ledger, instantiated with W34's frozen arms.

Counts (from experiments/results/w34-freeze/run.jsonl, no new route runs):
  - overlapping success sets of the two arms (w34, v85) and the ordered
    disjoint partition P1 = S_w34, P2 = S_v85 minus S_w34, complement C,
    by rows and by named input on its first frozen presentation (X2's rule),
    split by verdict; the union identity |S_w34 u S_v85| = |P1| + |P2| is
    checked;
  - the ordered partition of S_w34 by first-succeeding step (W34's 14
    steps) and its sum.
Complement members re-tested here, in-process: one random 3-SAT source of
W24's W14 panel (r3_200_4.2, SAT) and one W114 modulo-totalizer renaming
(k = 3, p = 2, n = 128, UNSAT): W34's route under trial() at 10 CPU s,
then V89 CDCL with a 120 CPU s slice (a SAT model is checked on the bytes).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x10_cover_ledger
Written by Opus (Claude Opus 5.5) for todo.md task X10.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import experiments.claude_x2_named_coverage as X2

OUT = Path('experiments/results/x10-cover-ledger')


def ledger(units):
    out = {}
    for truth in ('True', 'False', 'all'):
        us = [u for u in units if truth == 'all' or str(u['truth']) == truth]
        s1 = {i for i, u in enumerate(us) if u['w34']}
        s2 = {i for i, u in enumerate(us) if u['v85']}
        p1, p2 = s1, s2 - s1
        c = set(range(len(us))) - s1 - s2
        out[truth] = dict(n=len(us), S_w34=len(s1), S_v85=len(s2), overlap=len(s1 & s2), P1=len(p1), P2=len(p2),
                          complement=len(c), union=len(s1 | s2), identity=len(s1 | s2) == len(p1) + len(p2)
                          and len(p1) + len(p2) + len(c) == len(us))
    return out


def retest():
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w24_heldout_union as W24
    import experiments.claude_w34_freeze as W34
    import experiments.claude_w111_modulo_totalizer as W111
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cases = []
    for g, n, raw, t in W24.presentations():
        if g == 'w14' and n == 'random3:r3_200_4.2_2:original':
            cases.append((f'w24_{g}_{n}', [tuple(c) for c in raw], t))
            break
    raw, _, _ = W111.instance(3, 128, 2)
    cases.append(('w114_mto_3_2_128_renamed', V88.rename([tuple(c) for c in raw], 'w114:3:2:128:0'), False))
    rows = []
    for name, cnf, truth in cases:
        try:
            t = V89.safe_trial(cnf, truth, W34.route)          # W79.trial assumes UNSAT
        except V93.Slice:
            t = dict(answer=None, status='race', cpu_seconds=10.0)
        row = dict(name=name, truth=truth, clauses=len(cnf), w34_answer=t['answer'], w34_cpu=round(t['cpu_seconds'], 2),
                   w34_status=t['status'])
        t0 = time.process_time()
        try:
            res = V93.run_slice(lambda: V89.cdcl(list(cnf), Counter()), 120.0)
        except (V93.Slice, TimeoutError):
            res = None
        row['cdcl120'] = res[0] if res else 'budget'
        row['cdcl120_cpu'] = round(time.process_time() - t0, 2)
        if res and res[0] == 'SAT':
            row['model_satisfies'] = all(any(res[1].get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        rows.append(row)
        print(json.dumps(row), flush=True)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/w34-freeze/run.jsonl')]
    s = dict(rows_all=ledger(rows))
    held = [r for r in rows if r['source'] in ('w24', 'w27')]
    first = {}
    for r in held:
        b, _ = X2.base(r['panel'], r['name'])
        first.setdefault(f"{r['source']}:{r['panel']}:{b}", r)
    s['heldout_rows'] = ledger(held)
    s['heldout_named_first'] = ledger(list(first.values()))
    steps = Counter(r['w34_step'] for r in rows if r['w34'])
    s['w34_step_partition'] = dict(steps)
    s['w34_step_partition_sum'] = sum(steps.values())
    s['w34_decided'] = sum(r['w34'] for r in rows)
    s['w34_budget_stops'] = sum(r['w34_status'] == 'budget' for r in rows)
    s['complement_members_retested'] = retest()
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'complement_members_retested'}, indent=1))


if __name__ == '__main__':
    main()
