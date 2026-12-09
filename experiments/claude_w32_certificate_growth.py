"""W32: certificate size of a growing family.

Weak PHP UNSAT (k*n + 1 pigeons, n holes of capacity k) under Sinz,
totalizer (V62) and bubble, commander (V72) encodings, k = 2, 3,
n = 8, 16, 32, 64, 128 (inputs over 600,000 clauses skipped), original and
one clause shuffle (seed 32). For each: the capacity certificate found by
V74 with W13's canonical classes (60 CPU s cap for finding), written in
`oracle-cert-1` capacity_hall format and checked by
verifier/verify_certificate.py; and, for comparison, V89's CDCL RUP proof
(60 CPU s cap) and its size. Reported per input: certificate bytes, holes
with proofs, `ref` holes, proof lines, find / verify CPU; CDCL proof lines
or timeout. Growth exponents are least-squares fits of log(size) on log(n)
per encoding and k.

Run from the repository root: python3 -m experiments.claude_w32_certificate_growth
Written by Opus (Claude Opus 5.5) for todo.md task W32.
"""
from collections import Counter
import json
import math
from pathlib import Path
import random
import signal
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v64_emit_capacity as V64
import experiments.claude_v71_emit_tree as V71
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w13_invariant_holes as W13
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w32-certificate-growth')


class Cap(Exception):
    pass


def capped(fn, seconds):
    def expired(*_):
        raise Cap
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, seconds)
    t0 = time.process_time()
    try:
        return fn(), round(time.process_time() - t0, 3)
    except Cap:
        return None, round(time.process_time() - t0, 3)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def fit(ns, ys):
    pts = [(math.log(n), math.log(y)) for n, y in zip(ns, ys) if y]
    if len(pts) < 2:
        return None
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    return round(sum((x - mx) * (y - my) for x, y in pts) / sxx, 2) if sxx else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    certs = OUT / 'certs'
    certs.mkdir(exist_ok=True)
    rows = []
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp)):
        for k in (2, 3):
            for n in (8, 16, 32, 64, 128):
                raw = [tuple(c) for c in gen(k, n, False, e)]
                if len(raw) > 600_000:
                    continue
                sh = list(raw)
                random.Random(32).shuffle(sh)
                for p, cnf in (('original', raw), ('shuffled', sh)):
                    row = dict(encoding=e, k=k, n=n, presentation=p, clauses=len(cnf))
                    with W13.installed():
                        cert, cpu = capped(lambda: V74.find(cnf, Counter()), 60.0)
                    row['find_cpu'] = cpu
                    if cert:
                        name = f'{e}_{k}_{n}_{p}'
                        holes = V71.holes_out(cert)
                        V64.write(certs, name, cnf, holes, cert['pigeons'])
                        row.update(cert_bytes=(certs / f'{name}.cert.json').stat().st_size,
                                   proof_holes=sum('proof' in h for h in holes), ref_holes=sum('ref' in h for h in holes),
                                   proof_lines=sum(len(h.get('proof', [])) for h in holes), name=name)
                    if p == 'original':
                        norm = [tuple(c) for c in R.physical_normalize(cnf, Counter())]
                        res, cpu = capped(lambda: V89.cdcl(norm, Counter()), 60.0)
                        row['cdcl_cpu'] = cpu
                        row['cdcl_proof_lines'] = len(res[1]) if res and res[0] == 'UNSAT' else None
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    ver = V100.verify(certs)
    for r in rows:
        if 'name' in r:
            v = ver.get(r['name'], {})
            r['verified'] = bool(v.get('verified'))
            r['verify_cpu'] = v.get('cpu')
    s = {}
    for e in ('sinz', 'totalizer', 'bubble', 'commander'):
        for k in (2, 3):
            for p in ('original', 'shuffled'):
                g = [r for r in rows if (r['encoding'], r['k'], r['presentation']) == (e, k, p)]
                ok = [r for r in g if r.get('verified')]
                s[f'{e}|k{k}|{p}'] = dict(
                    n=[r['n'] for r in g], certified=[r['n'] for r in ok],
                    bytes=[r.get('cert_bytes') for r in g], proof_lines=[r.get('proof_lines') for r in g],
                    proof_holes=[r.get('proof_holes') for r in g], verify_cpu=[r.get('verify_cpu') for r in g],
                    cdcl_lines=[r.get('cdcl_proof_lines') for r in g],
                    exp_bytes=fit([r['n'] for r in ok], [r['cert_bytes'] for r in ok]),
                    exp_proof_lines=fit([r['n'] for r in ok], [r['proof_lines'] for r in ok]),
                    exp_verify_cpu=fit([r['n'] for r in ok], [max(r['verify_cpu'] or 0, 1e-3) for r in ok]))
    s['verified'] = sum(r.get('verified', False) for r in rows)
    s['emitted'] = sum('name' in r for r in rows)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
