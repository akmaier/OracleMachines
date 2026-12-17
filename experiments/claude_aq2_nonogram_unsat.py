"""AQ2: AP4's 15 x 15 count-mismatch nonograms (union timeouts) refuted with checked certificates within 60 s -- V89 CDCL
on the canonical source, its proof checked by verify_rup_array (300 s CDCL cap).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aq2_nonogram_unsat
Written by Opus (Claude Opus 5.5) for todo.md task AQ2.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/aq2-nonogram-unsat')


def main():
    import experiments.claude_ap4_nonogram as N
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for m, cnf in N.instances():
        if m['n'] != 15 or m['kind'] != 'count_mismatch':
            continue
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300)
        except V93.Slice:
            r = None
        t1 = time.process_time()
        row = dict(n=15, k=m['k'], clauses=len(cnf), cdcl=r[0] if r else 'timeout', cdcl_cpu=round(t1 - t, 2))
        if r and r[0] == 'UNSAT':
            ok = VRA.check_rup([list(c) for c in cnf], r[1])[0]
            row.update(lines=len(r[1]), check=bool(ok), check_cpu=round(time.process_time() - t1, 2), total_cpu=round(time.process_time() - t, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
