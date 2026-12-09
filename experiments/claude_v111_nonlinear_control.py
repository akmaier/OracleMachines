"""V111: negative control for `linear_modq` -- non-linear local constraints.

Same one-hot framework as V105 / V110 (variables over Z_3, exactly-one over 3
literals), but every constraint on three variables is a RANDOM relation:
about half of the 27 tuples allowed (forbidden tuples become clauses), so it
implies no non-trivial linear equation in general. Instances: n = 20, 40
variables, m / n in {0.5, 1, 1.5, 2}; 'planted' copies whose relations all
contain a planted solution's tuple (SAT by construction); truth for the
unplanted ones by V89's CDCL with a 60 s cap (unknown if it does not finish).
Frozen before inspection (seed 20261311).
Expectation: `linear_modq` (V110's generalized certificate, q = 3) decides
only instances whose contradiction is linear -- here essentially none -- and
never a SAT one; measure its cost (it brute-forces each constraint's 27
tuples and solves the nullspace) and how much the dispatch / CDCL decide.

Run from the repository root:
  python3 -m experiments.claude_v111_nonlinear_control --freeze   (once; commit)
  python3 -m experiments.claude_v111_nonlinear_control
Written by Opus (Claude Opus 5.5) for todo.md task V111.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import random
import signal
import sys
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v110_random_3lin as V110
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/claude-v111-nonlinear-control')
MANIFEST = OUT / 'manifest.json'
SEED = 20261311


def instance(rng, n, m, planted):
    sol = [rng.randrange(3) for _ in range(n)] if planted else None
    x = {(i, k): 3 * i + k + 1 for i in range(n) for k in range(3)}
    raw = []
    for i in range(n):
        raw.append(tuple(x[(i, k)] for k in range(3)))
        raw += [(-x[(i, a)], -x[(i, b)]) for a, b in combinations(range(3), 2)]
    for _ in range(m):
        idx = rng.sample(range(n), 3)
        tuples = list(product(range(3), repeat=3))
        allowed = set(rng.sample(tuples, 13))
        if planted:
            allowed.add(tuple(sol[i] for i in idx))
        for t in tuples:
            if t not in allowed:
                raw.append(tuple(-x[(i, v)] for i, v in zip(idx, t)))
    return raw


def cdcl_truth(raw, cap=60.0):
    def expired(*_):
        raise TimeoutError
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, cap)
    try:
        st, _ = V89.cdcl([tuple(c) for c in R.physical_normalize(raw, Counter())], Counter())
        return st == 'SAT'
    except TimeoutError:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def instances():
    rng = random.Random(SEED)
    out = []
    for n in (20, 40):
        for ratio in (0.5, 1.0, 1.5, 2.0):
            for s in range(2):
                out.append(('random', n, ratio, s, instance(rng, n, round(ratio * n), False)))
                out.append(('planted', n, ratio, s, instance(rng, n, round(ratio * n), True)))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for f, n, ratio, s, raw in instances():
        truth = True if f == 'planted' else cdcl_truth(raw)
        rows.append(dict(family=f, n=n, ratio=ratio, seed=s, truth=truth, clauses=len(raw),
                         sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))))
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)}; truth {Counter(r["truth"] for r in rows)}')


def run():
    man = json.loads(MANIFEST.read_text())['inputs']
    route = V110.route_for(3)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, n, ratio, s, raw), m in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            truth = m['truth']
            row = dict(family=f, n=n, ratio=ratio, seed=s, truth=truth)
            t = V89.safe_trial([tuple(c) for c in raw], truth if truth is not None else False, route) \
                if truth is not True else V89.safe_trial([tuple(c) for c in raw], True, route)
            row['linear'] = t['answer'] is not None
            row['linear_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(by_truth={str(k): dict(n=sum(r['truth'] == k for r in rows), linear=sum(r['linear'] for r in rows if r['truth'] == k))
                       for k in (True, False, None)},
             max_cpu=max(r['linear_cpu'] for r in rows), total_cpu=round(sum(r['linear_cpu'] for r in rows), 2),
             sat_certified=sum(r['linear'] for r in rows if r['truth'] is True))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
