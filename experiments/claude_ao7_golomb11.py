"""AO7: Golomb rulers with m = 11 marks -- L = 72 (optimal, SAT) by AM3's branch and bound within 60 s (model checked on
AL4's encoding), and L = 71 (UNSAT) by V89 CDCL with a checked RUP proof (verify_rup_array) within 3,600 s (else the measured gap).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao7_golomb11
Written by Opus (Claude Opus 5.5) for todo.md task AO7.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/ao7-golomb11')


def main():
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_am3_golomb_sat as AM3
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: AM3.search(11, 72), 60.0)
    except V93.Slice:
        r = None
    cpu = round(time.process_time() - t, 2)
    if r and r[0]:
        cnf = AL4.golomb(11, 72)
        val = AM3.model(11, 72, set(r[0]))
        out['sat'] = dict(ruler=r[0], nodes=r[1], search_cpu=cpu, model_ok=all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf))
    else:
        out['sat'] = dict(result='timeout' if r is None else 'none', search_cpu=cpu)
    print(json.dumps(out['sat']), flush=True)
    cnf = AL4.golomb(11, 71)
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 3600.0)
    except V93.Slice:
        r = None
    t1 = time.process_time()
    out['unsat'] = dict(clauses=len(cnf), cdcl=r[0] if r else 'timeout', cdcl_cpu=round(t1 - t, 1))
    if r and r[0] == 'UNSAT':
        ok = VRA.check_rup([list(c) for c in cnf], r[1])[0]
        out['unsat'].update(proof_lines=len(r[1]), check=bool(ok), check_cpu=round(time.process_time() - t1, 1),
                            total_cpu=round(time.process_time() - t, 1))
    print(json.dumps(out['unsat']), flush=True)
    out['load'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
