"""V86: certificate size against RUP proof size, by family and size.

For instances decided by structural certificates, compare
  * the certificate: its size (pigeons + holes, equations, per-hole proof
    lines) and its checker's CPU;
  * a CDCL RUP refutation of the same instance (V36, at most 60 CPU s): its
    lemma count and V18's check CPU (or 'none within 60 s').
Families (UNSAT by construction):
  capacity  weak PHP, Sinz at-most-2 (V62.wphp), n = 4, 8, 16, 32, 64 (V81 route)
  counting  PHP(n+1, n), n = 6, 8, 10, 12, 16, 20 (V41)
  gf2       Tseitin, random d-regular, direct encoding, d = 8, 10, 12, 14, v = 20 (V76)
  hall      mutilated chessboard, m = 4, 8, 12, 16, 20 (V46)

Run from the repository root: python3 -m experiments.claude_v86_certificate_sizes
Written by Opus (Claude Opus 5.5) for todo.md task V86.
"""
from collections import Counter
import json
from pathlib import Path
import random
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v41_cardinality as V41
import experiments.claude_v43_proof_zoo as V43
import experiments.claude_v45_encoding_robustness as V45
import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v47_wide_xor as V47
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import php

OUT = Path('experiments/results/claude-v86-certificate-sizes')
CDCL_CAP = 60.0


def timed(f, *a):
    t = time.process_time()
    r = f(*a)
    return r, round(time.process_time() - t, 3)


def capacity_cert(cnf):
    saved = V74.capacity
    V74.capacity = V81.fast_capacity
    try:
        cert = V74.find(cnf, Counter())
    finally:
        V74.capacity = saved
    if cert is None:
        cert = V74.find(cnf, Counter())
    return cert


def certificate(fam, cnf):
    if fam == 'capacity':
        cert, t_find = timed(capacity_cert, cnf)
        ok, t_chk = timed(V68.check, cnf, cert)
        size = dict(pigeons=len(cert['pigeons']), holes=sum(not h.get('carrier') for h in cert['holes']),
                    proof_lines=sum(len(h.get('proof', ())) for h in cert['holes']))
    elif fam == 'counting':
        norm = [tuple(c) for c in R.physical_normalize(cnf, Counter())]
        cert, t_find = timed(V41.find, norm)
        ok, t_chk = timed(V41.check, norm, cert)
        size = dict(pigeons=len(cert['pigeons']), holes=len(cert['holes']))
    elif fam == 'gf2':
        eqs, t1 = timed(V47.detect_wide, cnf, 16)
        sel, t2 = timed(V40.solve, eqs)
        t_find = round(t1 + t2, 3)
        ok, t_chk = timed(V40.check, cnf, eqs, sel)
        size = dict(equations=len(sel), clauses_rechecked=sum(1 << (len(eqs[i][0]) - 1) for i in sel))
    else:
        cert, t_find = timed(V46.find, cnf)
        ok, t_chk = timed(V46.check, cnf, cert)
        size = dict(pigeons=len(cert['pigeons']), holes=len(cert['holes']))
    return dict(ok=bool(ok), find_cpu=t_find, check_cpu=t_chk, **size)


def rup(cnf):
    norm = [tuple(c) for c in R.physical_normalize(cnf, Counter())]
    proof, t = timed(V62.refute, norm, CDCL_CAP)
    if proof is None:
        return dict(rup_lines=None, rup_cpu=t)
    ok, t_chk = timed(lambda: V18.check(norm, proof)[0])
    return dict(rup_lines=len(proof), rup_cpu=t, rup_check_cpu=t_chk, rup_ok=bool(ok))


def instances():
    rng = random.Random(86)
    out = [('capacity', f'wphp_sinz_2_{n}', V62.wphp(2, n, False, 'sinz')) for n in (4, 8, 16, 32, 64)]
    out += [('counting', f'php_{n}', php(n + 1, n)) for n in (6, 8, 10, 12, 16, 20)]
    out += [('gf2', f'tseitin_d{d}', V45.tseitin_d(rng, 20, d, False)) for d in (8, 10, 12, 14)]
    out += [('hall', f'mutilated_{m}', V43.mutilated(m, True)) for m in (4, 8, 12, 16, 20)]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, name, raw in instances():
            cnf = [tuple(c) for c in raw]
            row = dict(family=fam, name=name, clauses=len(cnf), **certificate(fam, cnf), **rup(cnf))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
