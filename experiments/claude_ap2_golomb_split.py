"""AP2: AN9's Golomb m = 10, L = 54 (UNSAT) refuted with a verifier-v3 'split' certificate within 3,600 s -- split on the
marks at positions 1..6 (sep = x_1..x_6, 64 cases), one V89 CDCL refutation per case (sub-CNF = the source plus the
case's units), each proof inline as kind 'rup'; the whole certificate checked by verify_certificate_v3.check_split.
CPU budget: 3,600 s for all cases together (each case gets the remaining budget); the check is timed separately.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap2_golomb_split WORK
Written by Opus (Claude Opus 5.5) for todo.md task AP2.
"""
from collections import Counter
from itertools import product
import hashlib
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v3 as V3   # noqa: E402

OUT = Path('experiments/results/ap2-golomb-split')
BUDGET = 3600.0


def main(work):
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = AL4.golomb(10, 54)
    sep = [p + 1 for p in range(1, 7)]                    # x_1 .. x_6
    cases, rows, spent = [], [], 0.0
    t_all = time.process_time()
    for bits in product((0, 1), repeat=len(sep)):
        sigma = [v if b else -v for v, b in zip(sep, bits)]
        left = BUDGET - (time.process_time() - t_all)
        if left <= 1:
            rows.append(dict(sigma=sigma, result='budget'))
            break
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf] + [[l] for l in sigma], Counter()), left)
        except V93.Slice:
            r = None
        cpu = round(time.process_time() - t, 2)
        res = r[0] if r else 'timeout'
        rows.append(dict(sigma=sigma, result=res, cpu=cpu, lines=len(r[1]) if r and res == 'UNSAT' else None))
        print(json.dumps(rows[-1]), flush=True)
        if res != 'UNSAT':
            break
        cases.append(dict(sigma=sigma, clauses=list(range(len(cnf))), sub=dict(kind='rup', proof_lines=r[1])))
    total = round(time.process_time() - t_all, 1)
    out = dict(cases_done=sum(r['result'] == 'UNSAT' for r in rows), cases_total=2 ** len(sep), solve_cpu=total,
               max_case_cpu=max((r.get('cpu') or 0) for r in rows), lines=sum((r.get('lines') or 0) for r in rows),
               stopped=[r for r in rows if r['result'] != 'UNSAT'][:1])
    if out['cases_done'] == 2 ** len(sep):
        cert = dict(format='oracle-cert-3', kind='split', sep=sep, cases=cases)
        t = time.process_time()
        ok, why = V3.check_split([tuple(c) for c in cnf], cert)
        out.update(check=[bool(ok), why], check_cpu=round(time.process_time() - t, 1))
    out['load'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(dict(out, cases=rows), indent=1))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp')
