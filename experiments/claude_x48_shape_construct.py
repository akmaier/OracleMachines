"""X48: generator-free construct by hole-shape equality (growing-family bound).

X41 / X44 / X47 need the generator family (regeneration plus multiset
confirmation). Here no generator is used:
  1 structure   W84's pigeon family (m pigeons) and the components of the
                remaining clauses (n holes); k = (m - 1) / n
  2 shape       per hole: local = its component's clauses in source order,
                lits = its occupying pigeon literals in order of first
                occurrence in local (then the rest in pigeon order);
                require canon_signed(lits, local) equal for all holes
                (verify_certificate_v4.canon_signed)
  3 one proof   V89 CDCL on hole 0's local clauses plus the verifier's
                sequential at-least-(k + 1) counter over lits; its RUP
                trace is hole 0's proof
  4 refs        every other hole: {lits, c = k, local, ref: 0, signed: true}
Claim (growing-family bound). If all holes share one signed canonical
form, the certificate has exactly one hole proof whatever n is, and v4
accepts it iff that proof is a valid RUP refutation of hole 0's problem:
each referencing hole's at-most-k claim follows from hole 0's by the
bijection in v4's soundness argument; capacities n * k < m = n * k + 1.
Lines therefore depend only on the hole problem (m, k and the encoding),
never on the generator or on n except through m.
Measured: V62 Sinz / totalizer and V72 order / adder / bubble / commander
weak PHP at k = 2, 3, 4 and n = 16, 64 (and 256 for k = 2), plus V88
renamings at n = 64 (signs flipped: shape must still match). Checked by
verifier/verify_certificate_v4.py. Reported: shape equal or the first
mismatch, proof lines, build / verify CPU.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x48_shape_construct
Written by Opus (Claude Opus 5.5) for todo.md task X48.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w6_cold_union as W6

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x48-shape-construct')
GEN = {'sinz': lambda k, n: V62.wphp(k, n, False, 'sinz'), 'totalizer': lambda k, n: V62.wphp(k, n, False, 'totalizer'),
       'order': lambda k, n: V72.wphp(k, n, False, 'order'), 'adder': lambda k, n: V72.wphp(k, n, False, 'adder'),
       'bubble': lambda k, n: V72.wphp(k, n, False, 'bubble'), 'commander': lambda k, n: V72.wphp(k, n, False, 'commander')}


def construct(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    rest = [c for c in cnf if tuple(c) not in famset]
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    m = len(fam)
    occ = defaultdict(list)
    for c in fam:
        for l in c:
            occ[find(abs(l))].append(l)
    n = len(occ)
    if n < 2 or (m - 1) % n:
        return None, dict(stage='structure', m=m, n=n)
    k = (m - 1) // n
    local = defaultdict(list)
    for c in rest:
        local[find(abs(c[0]))].append(list(c))
    holes = []
    for h in sorted(occ, key=lambda h: min(abs(l) for l in occ[h])):
        pos = {abs(l): l for l in occ[h]}
        order, seen = [], set()
        for c in local[h]:
            for l in c:
                if abs(l) in pos and abs(l) not in seen:
                    seen.add(abs(l))
                    order.append(pos[abs(l)])
        order += [l for l in occ[h] if abs(l) not in seen]
        holes.append(dict(lits=order, local=local[h]))
    c0 = V4.canon_signed(holes[0]['lits'], holes[0]['local'])
    for i, h in enumerate(holes[1:], 1):
        if V4.canon_signed(h['lits'], h['local']) != c0:
            return None, dict(stage='shape', m=m, n=n, k=k, first_mismatch=i)
    h0 = holes[0]
    top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])   # as the verifier numbers the counter
    prob = [tuple(c) for c in V1.normalize(h0['local'] + V1.at_least(list(h0['lits']), k + 1, top))]
    st, proof = V89.cdcl(prob, Counter())
    if st != 'UNSAT':
        return None, dict(stage='hole_sat', m=m, n=n, k=k)
    out = [dict(lits=h0['lits'], c=k, local=h0['local'], counter='sequential', proof=[list(c) for c in proof])]
    out += [dict(lits=h['lits'], c=k, local=h['local'], counter='sequential', ref=0, signed=True) for h in holes[1:]]
    return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), dict(m=m, n=n, k=k, proof_lines=len(proof))


def rename(cnf, key):
    rng = random.Random(f'88:{key}')
    G = {v for v in sorted({abs(l) for c in cnf for l in c}) if rng.random() < 0.5}
    return [tuple(-l if abs(l) in G else l for l in c) for c in cnf]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    cases = [(f, k, n, False) for f in GEN for k in (2, 3, 4) for n in (16, 64)] + [(f, 2, 256, False) for f in GEN] \
        + [(f, 3, 64, True) for f in GEN]
    rows = []
    for fam, k, n, ren in cases:
        cnf = [tuple(c) for c in GEN[fam](k, n)]
        if ren:
            cnf = rename(cnf, f'x48:{fam}:{k}:{n}')
        text = W6.dimacs([list(c) for c in cnf]).encode()
        t0 = time.process_time()
        cert, info = construct(cnf)
        row = dict(family=fam, k=k, n=n, renamed=ren, clauses=len(cnf), build_cpu=round(time.process_time() - t0, 2),
                   **{('found_' + a if a in ('k', 'n') else a): v for a, v in info.items()})
        if cert is None:
            row['result'] = 'declined'
        else:
            (d / 'r.cnf').write_bytes(text)
            p = d / 'r.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
            t0 = time.process_time()
            ok, why = V4.verify(p)
            row.update(result='verified' if ok else 'rejected', reason=why, verify_cpu=round(time.process_time() - t0, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), verified=sum(r['result'] == 'verified' for r in rows),
             declined={f'{r["family"]}_{r["k"]}_{r["n"]}{"_ren" if r["renamed"] else ""}': r.get('stage') for r in rows if r['result'] == 'declined'},
             rejected=sum(r['result'] == 'rejected' for r in rows),
             lines_by_family={f: {f'{r["k"]}_{r["n"]}': r.get('proof_lines') for r in rows if r['family'] == f and not r['renamed']} for f in GEN})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
