"""AN2: AM10's graceful K6 (UNSAT; odd degrees, so no parity argument) -- a checked refutation within 60 s?
Arms: plain V89 CDCL on the source with a checked RUP proof (cap 300 s); and, as a probe of the residual's difficulty,
V89 on the source plus an unjustified symmetry-breaking predicate 'vertex labels increasing' (K6 is vertex-transitive:
every labelling has a sorted relabelling), CDCL time only (cap 120 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an2_k6_graceful
Written by Opus (Claude Opus 5.5) for todo.md task AN2.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/an2-k6-graceful')


def main():
    import experiments.claude_am10_graceful_complete as AM10
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    nv, E = AM10.complete(6)
    cnf, x, y = AM10.graceful_graph(nv, E)
    q = len(E)
    out = dict(clauses=len(cnf))
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300)
    except V93.Slice:
        r = None
    out['plain'] = dict(result=r[0] if r else 'timeout', cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        t1 = time.process_time()
        out['plain']['check'] = bool(VRA.check_rup([list(c) for c in cnf], r[1])[0])
        out['plain']['check_cpu'] = round(time.process_time() - t1, 1)
    sbp = [(-x(i, a), -x(i + 1, b)) for i in range(nv - 1) for a in range(q + 1) for b in range(q + 1) if b <= a]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf + sbp], Counter())[0], 120)
    except V93.Slice:
        r = None
    out['sorted_probe'] = dict(result=r or 'timeout', cpu=round(time.process_time() - t, 2), sbp_clauses=len(sbp))
    out['load'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
