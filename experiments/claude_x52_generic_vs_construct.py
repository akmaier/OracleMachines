"""X52: generic proofs versus explicit constructions at the k = 3, n = 32 boundary.

W69's generic UP-k-exclusive proof (309,137 lines at k = 3, n = 32) took
2.3-6.7 h to verify. Measured here on the same six encodings (V62 subset /
Sinz / totalizer, V72 bubble / commander / order) at k = 3, n = 16, 32, 64
and k = 4, n = 16, 32, each checked by the standalone verifier (v1; these
certificates use plain refs, which v4 passes to v1 unchanged):
  w78      W78's shorter generic proof, C(m-1, k) + ... lines; built and
           verified only when its predicted length is <= CAP (200,000),
           otherwise the predicted length is reported
  explicit the encoding's own construction: W42 (Sinz), W93 (totalizer
           tree counter), W44 (bubble), W70 (commander), X31 (order);
           subset: `subsets` mode (hole clauses are in the source, 0 lines);
           subset sources above 4 M clauses (n * C(m, k + 1)) are skipped
  shape    X48's generator-free single CDCL proof (oracle-cert-4, v4)
Reported per (encoding, k, n): proof lines, build and verify CPU; fitted
exponent of lines in n (log-log between consecutive n); which fit 10 s.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x52_generic_vs_construct
Written by Opus (Claude Opus 5.5) for todo.md task X52.
"""
import hashlib
import json
from math import comb, log
from pathlib import Path
import random
import sys
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_w69_up_k_exclusive as W69
import experiments.claude_w78_short_up_k as W78
import experiments.claude_x48_shape_construct as X48

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x52-generic-vs-construct')
CAP = 200_000
ENCS = ('subset', 'sinz', 'totalizer', 'bubble', 'commander', 'order')
CASES = [(3, 16), (3, 32), (3, 64), (4, 16), (4, 32)]


def explicit(enc, k, n):
    return _explicit(enc, k, n)[:2]                 # builders return (raw, cert, ...) with extra counts


SUBSET_CAP = 4_000_000                              # source clauses for the binomial (subset) encoding


def _explicit(enc, k, n):
    if enc == 'sinz':
        import experiments.claude_w42_sinz_proof as W42
        return W42.certificate(k, n)
    if enc == 'totalizer':
        import experiments.claude_w93_totalizer_up_tree as W93
        return W93.certificate(n, k)
    if enc == 'bubble':
        import experiments.claude_w44_bubble_proof as W44
        return W44.certificate(k, n, random.Random(52052))
    if enc == 'commander':
        import experiments.claude_w70_commander_small as W70
        return W70.certificate(k, n)
    if enc == 'order':
        import experiments.claude_x31_chain_constructions as X31
        return X31.order_certificate(k, n)
    raw, pigeons, holes = W69.php(k, n, enc)
    return raw, dict(kind='capacity_hall', pigeons=pigeons,
                     holes=[dict(lits=vs, c=k, subsets=True) for vs, _ in holes])


def check(d, raw, cert, fmt, ver):
    text = W6.dimacs([list(c) for c in raw]).encode()
    (d / 'r.cnf').write_bytes(text)
    p = d / 'r.cert.json'
    p.write_text(json.dumps(dict(format=fmt, cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = ver(p)
    return ok, why, round(time.process_time() - t0, 2)


def lines(cert):
    return sum(len(h.get('proof', [])) for h in cert['holes'])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in ENCS:
        for k, n in CASES:
            m = k * n + 1
            row = dict(encoding=enc, k=k, n=n, m=m, w78_predicted=W78.predicted(k, m))
            if row['w78_predicted'] <= CAP and not (enc == 'subset' and n * comb(m, k + 1) > SUBSET_CAP):
                t0 = time.process_time()
                raw, cert = W78.certificate(k, n, enc)
                b = round(time.process_time() - t0, 2)
                ok, why, v = check(d, raw, cert, 'oracle-cert-1', V1.verify)
                row['w78'] = dict(lines=lines(cert), build_cpu=b, verify_cpu=v, verified=ok, reason=why)
            if enc == 'subset' and n * comb(m, k + 1) > SUBSET_CAP:
                row['explicit'] = dict(skipped=f'source has {n * comb(m, k + 1):,} subset clauses')
                row['w78'] = row.get('w78') or dict(skipped='source too large')
                rows.append(row)
                print(json.dumps(row), flush=True)
                continue
            t0 = time.process_time()
            raw, cert = explicit(enc, k, n)
            b = round(time.process_time() - t0, 2)
            ok, why, v = check(d, raw, cert, 'oracle-cert-1', V1.verify)
            row['explicit'] = dict(lines=lines(cert), build_cpu=b, verify_cpu=v, verified=ok, reason=why, clauses=len(raw))
            if enc != 'subset':
                gen = X48.GEN[enc]
                raw = [tuple(c) for c in gen(k, n)]
                t0 = time.process_time()
                cert, info = X48.construct(raw)
                b = round(time.process_time() - t0, 2)
                if cert is None:
                    row['shape'] = dict(declined=info)
                else:
                    ok, why, v = check(d, raw, cert, 'oracle-cert-4', V4.verify)
                    row['shape'] = dict(lines=lines(cert), build_cpu=b, verify_cpu=v, verified=ok, reason=why)
            rows.append(row)
            print(json.dumps(row), flush=True)
    fits = {}
    for enc in ENCS:
        for arm in ('w78', 'explicit', 'shape'):
            for k in (3, 4):
                pts = [(r['n'], r[arm]['lines']) for r in rows if r['encoding'] == enc and r['k'] == k and arm in r
                       and r[arm].get('lines')]
                fits[f'{enc}_{arm}_k{k}'] = [round(log(b[1] / a[1]) / log(b[0] / a[0]), 2) for a, b in zip(pts, pts[1:])]
    within = lambda arm: sum(1 for r in rows if arm in r and r[arm].get('verified') and r[arm]['build_cpu'] + r[arm]['verify_cpu'] <= 10)
    s = dict(n=len(rows), verified={a: sum(1 for r in rows if a in r and r[a].get('verified')) for a in ('w78', 'explicit', 'shape')},
             attempted={a: sum(1 for r in rows if a in r and 'lines' in r[a]) for a in ('w78', 'explicit', 'shape')},
             within_10s={a: within(a) for a in ('w78', 'explicit', 'shape')}, exponents=fits)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
