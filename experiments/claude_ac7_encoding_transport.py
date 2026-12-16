"""AC7: one hole proof across *different* encodings at the same capacity: transporting a sinz hole proof to order holes.

Skeleton: verifier v4's capacity_hall (pigeons, holes with 'at most c' claims checked by RUP against the hole's local
clauses plus a verifier-built counter, signed references for renamed holes of the same class, and the global count
sum c < #pigeons). Only the per-hole claim depends on the encoding.
Interface relation. Both sinz (V62.enc_sinz) and order (V72.enc_order) are prefix counters over the hole's literals
v_0 .. v_(m-1) (in pigeon order): an auxiliary a(i, j) means "at least j + 1 of v_0 .. v_i" (sinz: one direction,
levels j < k, i < m - 1; order: both directions, levels j <= k). The layout is recovered from the local clauses by one
rule for both encodings (layout()): a(i, 0) is the positive auxiliary of the binary clause (-v_i, a); a(i, j >= 1) is the
positive auxiliary of the ternary (-v_i, -a(i-1, j-1), a); a(i-1, j) is the other variable of the binary (-y, a(i, j)).
Transport phi: sinz a(i, j) -> order a(i, j) (j < k), v_i -> v_i. The lifted proof on the order hole = phi(every sinz
local clause) as RUP lines over the order hole's local clauses (+ counter), then phi(the sinz proof), with the counter's
variables shifted from the sinz hole's top to the order hole's top (v4 builds the counter above the hole's top).
Measured, for k = 2, 3 and n = 20, 48, 116 (m = k n + 1; X253's misses are n = 116, k = 3 for order / sinz):
  class compilation   the sinz proof (W42 via X46.certificate) and, for comparison, the order proof compiled directly
                      (X31 via X46.certificate)
  transport           layout recovery + phi + lines, and the RUP check of the lifted proof on the order hole
  formula             mixed wphp (even holes sinz, odd holes order, same k): v4 certificate = hole 0 sinz carrier, hole 1
                      order carrier with the transported proof, the other holes signed references to their class
                      (same-encoding renamings: the controls); verified by verifier v4 on the bytes
  changed capacity    an order hole over the same m literals with capacity k - 1 and k + 1: the transported sinz-k proof,
                      claimed at the hole's own capacity, must be rejected (first failing line reported)
  SAT sibling         the mixed formula with m = k n pigeons (n = 20; second pass 'WORK sat'): carriers' hole proofs
                      compiled directly (the transported proof is for k n + 1 literals), same certificate shape; the
                      per-hole claims are true, so v4 must reject on the global count
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac7_encoding_transport WORK
Written by Opus (Claude Opus 5.5) for todo.md task AC7.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as V1   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/ac7-encoding-transport')


def mixed_wphp(k, n, sat, pattern):
    """pattern(j) -> 'sinz' | 'order'; returns cnf, pigeons, holes (lits in pigeon order, local)."""
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    m = k * n + (0 if sat else 1)
    x = lambda i, j: i * n + j + 1
    pigeons = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        lits = [x(i, j) for i in range(m)]
        enc = pattern(j)
        local = (V62.enc_sinz if enc == 'sinz' else V72.enc_order)(lits, k, fresh)
        holes.append(dict(enc=enc, lits=lits, local=[tuple(c) for c in local]))
    cnf = list(pigeons) + [c for h in holes for c in h['local']]
    return cnf, pigeons, holes


def layout(lits, local):
    pos = {v: i for i, v in enumerate(lits)}
    litset = set(lits)
    a = {}
    bins = [c for c in local if len(c) == 2]
    ters = [c for c in local if len(c) == 3]
    for c in bins:                                       # (-v_i, +a): a(i, 0)
        neg = [l for l in c if l < 0 and -l in litset]
        posa = [l for l in c if l > 0 and l not in litset]
        if len(neg) == 1 and len(posa) == 1:
            a[(pos[-neg[0]], 0)] = posa[0]
    changed = True
    while changed:
        changed = False
        inv = {v: key for key, v in a.items()}
        for c in ters:                                   # (-v_i, -a(i-1, j-1), +a(i, j))
            neg_l = [l for l in c if l < 0 and -l in litset]
            neg_a = [l for l in c if l < 0 and -l not in litset]
            pos_a = [l for l in c if l > 0 and l not in litset]
            if len(neg_l) == 1 and len(neg_a) == 1 and len(pos_a) == 1 and -neg_a[0] in inv:
                i = pos[-neg_l[0]]
                pi, pj = inv[-neg_a[0]]
                if pi == i - 1 and (i, pj + 1) not in a:
                    a[(i, pj + 1)] = pos_a[0]
                    changed = True
        inv = {v: key for key, v in a.items()}
        for c in bins:                                   # (-a(i-1, j), +a(i, j))
            if len(c) == 2 and all(abs(l) not in litset for l in c):
                y = [l for l in c if l < 0]
                z = [l for l in c if l > 0]
                if len(y) == 1 and len(z) == 1 and z[0] in inv and -y[0] not in inv:
                    i, j = inv[z[0]]
                    if (i - 1, j) not in a:
                        a[(i - 1, j)] = -y[0]
                        changed = True
    return a


def transport(src_lits, src_local, src_proof, dst_lits, dst_local, k):
    t0 = time.process_time()
    la, lb = layout(src_lits, src_local), layout(dst_lits, dst_local)
    phi = {v: w for v, w in zip(src_lits, dst_lits)}
    for key, v in la.items():
        if key[1] < k:
            if key not in lb:
                return None, dict(stage='layout', missing=list(key))
            phi[v] = lb[key]
    src_top = max([abs(l) for c in src_local for l in c] + [abs(l) for l in src_lits])
    dst_top = max([abs(l) for c in dst_local for l in c] + [abs(l) for l in dst_lits])
    srcvars = {abs(l) for c in src_local for l in c} | {abs(l) for l in src_lits}
    if srcvars - set(phi):
        return None, dict(stage='unmapped', n=len(srcvars - set(phi)))
    mp = lambda l: (1 if l > 0 else -1) * (phi[abs(l)] if abs(l) <= src_top else abs(l) - src_top + dst_top)
    lines = [[mp(l) for l in c] for c in src_local] + [[mp(l) for l in c] for c in src_proof]
    return lines, dict(stage='ok', layout_src=len(la), layout_dst=len(lb), cpu=round(time.process_time() - t0, 4))


def check_hole(lits, local, c, proof):
    t0 = time.process_time()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in lits])
    prob = V1.normalize([list(x) for x in local] + V1.at_least(list(lits), c + 1, top))
    ok, why = V1.check_rup(prob, proof)
    return bool(ok), why, round(time.process_time() - t0, 4)


def family_proof(enc, k, n):
    import experiments.claude_x46_shuffle_recovery as X46
    t0 = time.process_time()
    h = X46.certificate(enc, k, n)['holes'][0]
    return dict(lits=list(h['lits']), local=[tuple(c) for c in h['local']], proof=h['proof'], counter=h['counter'], c=h['c'],
                cpu=round(time.process_time() - t0, 4))


def certificate(k, n, sat, P):
    cnf, pigeons, holes = mixed_wphp(k, n, sat, lambda j: 'sinz' if j % 2 == 0 else 'order')
    out = []
    t0 = time.process_time()
    h0, h1 = holes[0], holes[1]
    lifted, info = transport(P['lits'], P['local'], P['proof'], h1['lits'], h1['local'], k)
    if lifted is None:
        return None, cnf, info
    sinz0 = transport(P['lits'], P['local'], P['proof'], h0['lits'], h0['local'], k)[0]   # same encoding: identity-shaped map
    for j, h in enumerate(holes):
        e = dict(lits=h['lits'], c=k, local=[list(c) for c in h['local']], counter='sequential')
        if j == 0:
            e['proof'] = sinz0
        elif j == 1:
            e['proof'] = lifted
        else:
            e.update(ref=j % 2, signed=True)
        out.append(e)
    info['build_cpu'] = round(time.process_time() - t0, 4)
    return dict(kind='capacity_hall', pigeons=[list(p) for p in pigeons], holes=out), cnf, info


def verify(cert, cnf, work, name):
    raw = (f'p cnf {max(abs(l) for c in cnf for l in c)} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    d = Path(work)
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
    t0 = time.process_time()
    ok, why = V4.verify(p)
    cpu = round(time.process_time() - t0, 3)
    for q in d.glob(f'{name}.*'):
        q.unlink()
    return dict(ok=bool(ok), why=why, verify_cpu=cpu, bytes=len(raw))


def changed_capacity(k, n, P):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    m = k * n + 1
    out = {}
    for kk in (k - 1, k + 1):
        if kk < 1:
            continue
        lits = list(range(1, m + 1))
        local = [tuple(c) for c in V72.enc_order(lits, kk, V62.Fresh(m))]
        lifted, info = transport(P['lits'], P['local'], P['proof'], lits, local, k)
        if lifted is None:
            out[f'k={kk}'] = dict(result='transport_declined', **info)
            continue
        ok, why, cpu = check_hole(lits, local, kk, lifted)
        out[f'k={kk}'] = dict(result='accepted' if ok else 'rejected', why=str(why)[:80], check_cpu=cpu, lines=len(lifted))
    return out


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for k in (2, 3):
        for n in (20, 48, 116):
            P = family_proof('sinz', k, n)
            Q = family_proof('order', k, n)
            row = dict(k=k, n=n, m=k * n + 1, sinz_compile_cpu=P['cpu'], sinz_proof_lines=len(P['proof']),
                       order_compile_cpu=Q['cpu'], order_proof_lines=len(Q['proof']))
            lifted, info = transport(P['lits'], P['local'], P['proof'], Q['lits'], Q['local'], k)
            row['transport'] = info
            if lifted is not None:
                ok, why, cpu = check_hole(Q['lits'], Q['local'], k, lifted)
                row['lifted'] = dict(ok=ok, why=str(why)[:80], lines=len(lifted), check_cpu=cpu)
                ok2, why2, cpu2 = check_hole(Q['lits'], Q['local'], k, Q['proof'])
                row['direct_order'] = dict(ok=ok2, lines=len(Q['proof']), check_cpu=cpu2)
            cert, cnf, cinfo = certificate(k, n, False, P)
            row['mixed_unsat'] = dict(cinfo, **(verify(cert, cnf, work, f'ac7_{k}_{n}_u') if cert else dict(ok=False, why='no cert')))
            cert_s, cnf_s, _ = certificate(k, n, True, P)
            row['mixed_sat_sibling'] = verify(cert_s, cnf_s, work, f'ac7_{k}_{n}_s') if cert_s else dict(ok=False, why='no cert')
            row['changed_capacity'] = changed_capacity(k, n, P)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__' and len(sys.argv) == 2:
    main(sys.argv[1])


def sat_sibling(k, n, work):
    """m = k n pigeons (SAT). Hole proofs compiled directly (V89 CDCL on local + counter, X54 trim) for the two
    carriers, the rest signed references; the per-hole claims are true, so only the global count can reject."""
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x54_trimmed_hole_proof as X54
    cnf, pigeons, holes = mixed_wphp(k, n, True, lambda j: 'sinz' if j % 2 == 0 else 'order')
    out = []
    t0 = time.process_time()
    for j, h in enumerate(holes):
        e = dict(lits=h['lits'], c=k, local=[list(c) for c in h['local']], counter='sequential')
        if j < 2:
            top = max([abs(l) for cl in h['local'] for l in cl] + [abs(l) for l in h['lits']])
            prob = [tuple(c) for c in V1.normalize([list(c) for c in h['local']] + V1.at_least(list(h['lits']), k + 1, top))]
            st, pf = V89.cdcl(prob, Counter())
            e['proof'] = X54.trim(prob, [list(c) for c in pf])
        else:
            e.update(ref=j % 2, signed=True)
        out.append(e)
    build = round(time.process_time() - t0, 3)
    st, model = V89.cdcl([list(c) for c in cnf], Counter())
    r = verify(dict(kind='capacity_hall', pigeons=[list(p) for p in pigeons], holes=out), cnf, work, f'ac7_{k}_{n}_sat')
    return dict(r, build_cpu=build, cdcl_truth=st)


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'sat':
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
    for row in rows:
        if row['n'] == 20:
            row['mixed_sat_sibling'] = sat_sibling(row['k'], row['n'], sys.argv[1])
            print(row['k'], row['mixed_sat_sibling'])
        else:
            row['mixed_sat_sibling'] = dict(ok=None, why='not built (n > 20: direct hole proof for m = k n not compiled)')
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


def check_hole_line(lits, local, line):
    """One line: RUP against the hole's local clauses alone (used by AD11 to locate the first failing mapped clause)."""
    ok, _ = V1.check_rup(V1.normalize([list(x) for x in local]), [list(line)])
    return bool(ok)
