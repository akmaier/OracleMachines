"""AR7 / AR12: Golomb m = 10, L = 54 split certificates (AP2's 6-position split and AQ11's 8-position split; V89 per
case, proofs kept) checked by verifier v15 (source normalized once, array RUP per case) and by v3 (check_split, per-case
normalization, v1's RUP).
AR7: the 6-position certificate under v15 in under 120 s, same verdict as v3 on it and on three tampered copies:
  drop_case  the last case removed (coverage);  no_empty  case 0's last proof line (the empty clause) removed;
  sigma_order  case 0's sigma reversed (sep order).
AR12: the 8-position certificate's lines and v3 check CPU against the 6-position one.
Certificates are written to WORK as golomb10_54_<k>.cert.json (oracle-cert-15) with golomb10_54_<k>.cnf beside them.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ar7_split_v15 WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks AR7 and AR12.
"""
from collections import Counter
import copy
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v3 as V3     # noqa: E402
import verify_certificate_v15 as V15   # noqa: E402

OUT = Path('experiments/results/ar7-split-v15')


def solve(cnf, width):
    import experiments.claude_v89_fast_cdcl as V89
    sep = [p + 1 for p in range(1, width + 1)]
    cases, t = [], time.process_time()
    for bits in product((0, 1), repeat=width):
        sigma = [v if b else -v for v, b in zip(sep, bits)]
        st, pr = V89.cdcl([list(c) for c in cnf] + [[l] for l in sigma], Counter())
        assert st == 'UNSAT'
        cases.append(dict(sigma=sigma, proof_lines=pr))
    return dict(sep=sep, cases=cases), round(time.process_time() - t, 1)


def as_v3(cert, m):
    return dict(format='oracle-cert-3', kind='split', sep=cert['sep'],
                cases=[dict(sigma=c['sigma'], clauses=list(range(m)), sub=dict(kind='rup', proof_lines=c['proof_lines'])) for c in cert['cases']])


def timed(fn, *a):
    t = time.process_time()
    ok, why = fn(*a)
    return dict(ok=bool(ok), reason=why, cpu=round(time.process_time() - t, 1))


def main(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al4_golomb as AL4
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    cnf = [tuple(c) for c in AL4.golomb(10, 54)]
    raw = AC17.dimacs(cnf)
    out = dict(clauses=len(cnf))
    save = lambda: (OUT / 'run.json').write_text(json.dumps(dict(out, load=os.getloadavg()), indent=1))
    for width in (6, 8):
        cert, solve_cpu = solve(cnf, width)
        name = f'golomb10_54_{width}'
        (work / f'{name}.cnf').write_bytes(raw)
        (work / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-15', kind='split', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        r = dict(cases=len(cert['cases']), lines=sum(len(c['proof_lines']) for c in cert['cases']), solve_cpu=solve_cpu)
        t = time.process_time()
        vf = V15.verify(work / f'{name}.cert.json')
        r['v15_file'] = dict(ok=bool(vf[0]), reason=vf[1], cpu=round(time.process_time() - t, 1))
        r['v15'] = timed(V15.check_split, cnf, cert)
        out[f'split{width}'] = r
        save()
        print(json.dumps({width: r}), flush=True)
        if width == 6:
            tam = {}
            d = copy.deepcopy(cert); d['cases'].pop(); tam['drop_case'] = d
            d = copy.deepcopy(cert); d['cases'][0]['proof_lines'] = d['cases'][0]['proof_lines'][:-1]; tam['no_empty'] = d
            d = copy.deepcopy(cert); d['cases'][0]['sigma'] = d['cases'][0]['sigma'][::-1]; tam['sigma_order'] = d
            out['tamper'] = {}
            for k, d in tam.items():
                out['tamper'][k] = dict(v15=timed(V15.check_split, cnf, d), v3=timed(V3.check_split, cnf, as_v3(d, len(cnf))))
                save()
                print(json.dumps({k: out['tamper'][k]}), flush=True)
        r['v3'] = timed(V3.check_split, cnf, as_v3(cert, len(cnf)))
        save()
        print(json.dumps({width: r}), flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
