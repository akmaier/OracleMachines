"""AP8: AO11's missed prefix-UNSAT Costas members (n = 14, 15) refuted with checked RUP proofs (V89 CDCL, proof checked by
verify_rup_array) within 300 s each, on the canonical AN4 encoding with AO11's prefixes.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap8_costas_unsat
Written by Opus (Claude Opus 5.5) for todo.md task AP8.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/ap8-costas-unsat')


def main():
    import experiments.claude_an4_costas as AN4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    man = json.loads(Path('experiments/results/ao11-costas/manifest.json').read_text())
    rows = []
    for n in (14, 15):
        prefix = next(m['prefix'] for m in man if m['n'] == n and m['kind'] == 'prefix')
        cnf = AN4.costas(n, prefix)
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 300.0)
        except V93.Slice:
            r = None
        t1 = time.process_time()
        row = dict(n=n, prefix=prefix, clauses=len(cnf), cdcl=r[0] if r else 'timeout', cdcl_cpu=round(t1 - t, 1))
        if r and r[0] == 'UNSAT':
            ok = VRA.check_rup([list(c) for c in cnf], r[1])[0]
            row.update(lines=len(r[1]), check=bool(ok), check_cpu=round(time.process_time() - t1, 1), total_cpu=round(time.process_time() - t, 1),
                       within_300s=(time.process_time() - t) <= 300)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
