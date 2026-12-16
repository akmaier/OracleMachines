"""AH1: AG9's subset-hole capacity certificate at every size -- proof, size formula, and a check on all plain wphp(k, n)
within a source-size bound, plus a mixed-hole control.

Plain wphp(k, n): P = k n + 1 pigeons, n holes of capacity k, variable x(p, h); pigeon clauses (x(p, 1) v .. v x(p, n));
hole h: every clause (-x(p_1, h) v .. v -x(p_(k+1), h)) over (k+1)-subsets of the pigeons. Certificate (oracle-cert-4,
capacity_hall): all P pigeon clauses and all n holes {lits: [x(1, h) .. x(P, h)], c: k, subsets: true}.
Size formula (literals in the certificate's clause / literal lists): pigeons P n + hole literal lists n P = 2 n P, i.e.
at most twice the pigeon part of the source and below the source's n C(P, k+1) (k + 1) + P n literals for k >= 1, P >= 3.
v4's check visits n C(P, k+1) subset clauses (each a set lookup) plus O(P n): linear in the source.
Checked: every (k, n) with 1 <= k <= 6, 2 <= n <= 64 whose source has at most 300,000 clauses -- certificate built
directly, written next to the source, v4 verify (accept required), sizes compared with the formula, CPU recorded.
Mixed-hole control (k = 2, n = 4, and k = 3, n = 3): hole 0 re-encoded by Sinz's sequential counter (at most k), the
others subset-encoded; (a) the all-subsets certificate must be REJECTED by v4 (hole 0 lacks its subset clauses);
(b) with hole 0 justified by a CDCL capacity proof (AE5.hole_capacity, sequential counter) and the rest by subsets,
v4 must accept; the proof's lines are reported.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah1_subset_certificates WORK
Written by Opus (Claude Opus 5.5) for todo.md task AH1.
"""
import hashlib
from itertools import combinations
import json
from math import comb
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/ah1-subset-certificates')
LIMIT = 300_000


def wphp(k, n, sinz_hole=None):
    P = k * n + 1
    x = lambda p, h: p * n + h + 1
    cnf = [tuple(x(p, h) for h in range(n)) for p in range(P)]
    top = P * n
    for h in range(n):
        lits = [x(p, h) for p in range(P)]
        if h == sinz_hole:
            # Sinz LTseq at most k: s(i, j) = "at least j of the first i true"
            s = {}
            for i in range(P):
                for j in range(1, k + 1):
                    top += 1
                    s[(i, j)] = top
            for i in range(P):
                cnf.append((-lits[i], s[(i, 1)]))
                if i > 0:
                    for j in range(1, k + 1):
                        cnf.append((-s[(i - 1, j)], s[(i, j)]))
                        if j > 1:
                            cnf.append((-lits[i], -s[(i - 1, j - 1)], s[(i, j)]))
                    cnf.append((-lits[i], -s[(i - 1, k)]))
        else:
            cnf += [tuple(-l for l in sub) for sub in combinations(lits, k + 1)]
    return cnf, P, [[x(p, h) for p in range(P)] for h in range(n)]


def enc(cnf):
    return (f'p cnf {max(abs(l) for c in cnf for l in c)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def verify(d, name, raw, holes, pigeons):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), kind='capacity_hall',
                                 pigeons=pigeons, holes=holes)))
    t = time.process_time()
    ok, why = V4.verify(p)
    cpu = round(time.process_time() - t, 3)
    for q in d.glob(f'{name}.*'):
        q.unlink()
    return ok, why, cpu


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in range(1, 7):
        for n in range(2, 65):
            P = k * n + 1
            m = P + n * comb(P, k + 1)
            if m > LIMIT:
                continue
            cnf, P, hl = wphp(k, n)
            assert len(cnf) == m
            raw = enc(cnf)
            t = time.process_time()
            pigeons = [list(c) for c in cnf[:P]]
            holes = [dict(lits=l, c=k, subsets=True) for l in hl]
            build = round(time.process_time() - t, 4)
            cert_lits = sum(len(p) for p in pigeons) + sum(len(h['lits']) for h in holes)
            src_lits = sum(len(c) for c in cnf)
            ok, why, vcpu = verify(d, f'w{k}_{n}', raw, holes, pigeons)
            rows.append(dict(k=k, n=n, pigeons=P, clauses=m, source_literals=src_lits, cert_literals=cert_lits,
                             formula=2 * n * P, formula_ok=cert_lits == 2 * n * P, accepted=ok, why=why, build_cpu=build, verify_cpu=vcpu))
    print(len(rows), 'plain wphp checked', flush=True)
    ctrl = []
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae5_new_routes_audit as AE5
    for k, n in ((2, 4), (3, 3)):
        cnf, P, hl = wphp(k, n, sinz_hole=0)
        raw = enc(cnf)
        pigeons = [list(c) for c in cnf[:P]]
        all_sub = [dict(lits=l, c=k, subsets=True) for l in hl]
        a = verify(d, f'c{k}_{n}_a', raw, all_sub, pigeons)
        local0 = [c for c in cnf[P:] if any(abs(l) > P * n for l in c) or (len(c) == 2 and c[0] in [-x for x in hl[0]])]
        local0 = [c for c in cnf[P:] if any(abs(l) > P * n for l in c)]          # every clause with a Sinz auxiliary
        local0 += [c for c in cnf[P:] if all(abs(l) <= P * n for l in c) and set(-l for l in c) <= set(hl[0])]
        t = time.process_time()
        c0, pf = AE5.hole_capacity(dict(lits=hl[0], local=local0))
        pcpu = round(time.process_time() - t, 3)
        holes = [dict(lits=hl[0], c=k, local=[list(c) for c in local0], counter='sequential', proof=pf)] + all_sub[1:]
        b = verify(d, f'c{k}_{n}_b', raw, holes, pigeons)
        ctrl.append(dict(k=k, n=n, all_subsets_cert=dict(accepted=a[0], why=a[1]), hole0_capacity=c0, proof_lines=len(pf) if pf else None,
                         proof_cpu=pcpu, mixed_cert=dict(accepted=b[0], why=b[1], verify_cpu=b[2])))
    s = dict(plain=dict(n=len(rows), accepted=sum(r['accepted'] for r in rows), formula_ok=sum(r['formula_ok'] for r in rows),
                        cert_below_source=sum(r['cert_literals'] < r['source_literals'] for r in rows),
                        sizes=sorted({(r['k'], r['n']) for r in rows}), max_clauses=max(r['clauses'] for r in rows),
                        max_verify_cpu=max(r['verify_cpu'] for r in rows),
                        verify_cpu_per_1k_clauses=round(1000 * max(r['verify_cpu'] / r['clauses'] for r in rows if r['clauses'] > 10000), 4)),
             controls=ctrl)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s['plain'].items() if k != 'sizes'}, indent=1)); print(json.dumps(ctrl, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
