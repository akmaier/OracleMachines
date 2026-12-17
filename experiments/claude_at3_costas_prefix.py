"""AT3: AO11's prefix (UNSAT) Costas members n = 13 and 16 (AP8 did 14, 15) refuted with checked RUP proofs: V89 on the
canonical source in a 300 s slice, its proof checked by verify_rup_array.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at3_costas_prefix
Written by Opus (Claude Opus 5.5) for todo.md task AT3.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/at3-costas-prefix')


def main():
    import experiments.claude_ao11_costas as AO11
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for meta, cnf in AO11.instances():
        if meta['kind'] != 'prefix' or meta['n'] not in (13, 16):
            continue
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300.0)
        except V93.Slice:
            r = None
        t1 = time.process_time()
        row = dict(n=meta['n'], clauses=len(cnf), result=r[0] if r else 'timeout', cdcl_cpu=round(t1 - t, 2))
        if r and r[0] == 'UNSAT':
            ok, why, _ = VRA.check_rup([list(c) for c in cnf], r[1])
            row.update(lines=len(r[1]), check=bool(ok), reason=why, check_cpu=round(time.process_time() - t1, 2),
                       total_cpu=round(time.process_time() - t, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
