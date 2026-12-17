"""AK2 / AK3: AD4's affine GF(2) chains beyond its reachability rule (s = 20 - 32, d = 8 - 12) -- a linear rule that
tracks the reachable affine space by a basis; UNSAT certified by GF(2) sums of source XOR equations (verifier v14,
kind gf2_cover), SAT by a model from a linear solve for the control bits.

Generator: AD4's (experiments.claude_ad4_affine_chain.affine / affine_map), siblings from the Krylov space V (t >= d, so
the reachable set S_t is all of V): UNSAT R = V, SAT R = V minus one point (seeded). Signed permutation + clause shuffle
(AB3.signed_perm).
The rule (frozen with this commit; no variable numbers, signs or clause order):
  1. units -> x_0 (B_0, its value).
  2. layer peel as AD4: layer = unconsumed clauses touching B_(j-1); Y = their other variables; B_j = the variables of
     Y occurring outside the layer (ascending ID), |B_j| = s; the rest of Y is private. The run ends when only clauses
     over B_t are left.
  3. XOR recognition: the layer's clauses grouped by variable set must each be a full parity expansion
     (2^(w-1) clauses, one parity) -> equation XOR(vars) = rhs; otherwise decline.
  4. sparse Gauss-Jordan: pivot every output on its equation, then every private variable (ascending occurrence count)
     on a non-pivot equation containing it, substituting into all rows (combinations tracked as bitsets of equation
     indices). Private variables left without a pivot are the layer's controls. Leftover non-pivot rows must be empty
     (else decline). Output rows give x_j = M_j x_(j-1) + G_j u_j + r_j.
  5. reachable affine space: p_0 = x_0, D_0 = {}; p_j = M_j p_(j-1) + r_j, D_j = basis of M_j D_(j-1) + columns(G_j).
  6. end clauses (over B_t): enumerate p_t + span(D_t) (<= 2^20 points).
Decision. SAT: a point w of the space falsifying no end clause; controls from the linear system
x_t = p_t + sum_j M_t..M_(j+1) G_j u_j = w, then every layer's variables forward from its pivot rows; checked by clause
evaluation. UNSAT: for each h in a basis of D_t-perp, h_j = h M_t .. M_(j+1); per layer the sum of the output rows' equation
combinations over supp(h_j) (controls cancel, since h_j G_j = 0), plus the units of x_0 in supp(h_0): a GF(2) sum of
source equations equal to h . x_t = h . p_t. Certificate oracle-cert-14 gf2_cover (X = B_t), checked by v14.
Arms (one 10 s CPU slice each, V93.run_slice; decision and check inside): linear (rule + v14 / evaluation), cdcl (V89 +
verify_rup_array / evaluation).
Panel (frozen here): s in 20, 24, 28, 32; d in 8, 10, 12; t = 2s; seeds 'ak2:panel:s:d:k', k = 0, 1; both siblings.
UNSAT certificates also replayed through v14's CLI (outside the clock); tampers on one certificate.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak2_linear_chain [WORK]
Written by Opus (Claude Opus 5.5) for todo.md tasks AK2 / AK3.
"""
from collections import Counter, defaultdict
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v14 as V14   # noqa: E402
import verify_rup_array as VRA         # noqa: E402

OUT = Path('experiments/results/ak2-linear-chain')
CAP = 10.0


# ---------------------------------------------------------------- generator

def siblings(s, d, t, seed):
    import experiments.claude_ad4_affine_chain as AD4
    A, b = AD4.affine_map(s, d, seed)
    vec = lambda bits: sum(1 << i for i, x in enumerate(bits) if x)
    basis, v = [], vec(b)
    for _ in range(d):
        basis.append(v)
        v = AD4.apply(A, [0] * s, v, 0)
    V = {0}
    for bv in basis:
        V |= {x ^ bv for x in V}
    assert len(V) == 2 ** d
    drop = random.Random(f'ak2:drop:{seed}').choice(sorted(V))
    return {'unsat': sorted(V), 'sat': sorted(V - {drop})}


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ad4_affine_chain as AD4
    R = siblings(it['s'], it['d'], it['t'], it['seed'])[it['tag']]
    return AB3.signed_perm(AD4.affine(it['s'], it['d'], it['t'], R, it['seed']), f"ak2:perm:{it['seed']}:{it['tag']}")


# ---------------------------------------------------------------- rule

def xor_groups(clauses):
    """[(vars sorted, rhs)] or None if some variable set is not a full parity expansion."""
    g = defaultdict(set)
    for c in clauses:
        g[frozenset(abs(l) for l in c)].add(frozenset(c))
    out = []
    for vs, cs in g.items():
        if any(len(c) != len(vs) for c in cs):
            return None
        par = {sum(1 for l in c if l < 0) % 2 for c in cs}
        if len(par) != 1 or len(cs) != 2 ** (len(vs) - 1):
            return None
        out.append((sorted(vs), 1 - par.pop()))
    return out


def recognize(cnf):
    cnf = [tuple(c) for c in cnf]
    units = [c[0] for c in cnf if len(c) == 1]
    if not units or len({abs(u) for u in units}) != len(units):
        return None, 'units'
    B = sorted(abs(u) for u in units)
    s = len(B)
    p0 = sum(1 << i for i, v in enumerate(B) if v in units)
    eqs = [([abs(u)], 1 if u > 0 else 0) for u in sorted(units, key=abs)]      # global equation list
    unit_eq = {abs(u): k for k, u in enumerate(sorted(units, key=abs))}
    consumed = {i for i, c in enumerate(cnf) if len(c) == 1}
    occ = defaultdict(set)
    for i, c in enumerate(cnf):
        for l in c:
            occ[abs(l)].add(i)
    layers = []
    while True:
        Bs = set(B)
        Cj = {i for v in B for i in occ[v] if i not in consumed}
        if all({abs(l) for l in cnf[i]} <= Bs for i in Cj):
            break
        Cj = {i for i in Cj if any(abs(l) not in Bs for l in cnf[i])}
        Y = {abs(l) for i in Cj for l in cnf[i]} - Bs
        nB = sorted(v for v in Y if not occ[v] <= Cj)
        if len(nB) != s:
            return None, f'interface at layer {len(layers) + 1}: {len(nB)}'
        private = Y - set(nB)
        grp = xor_groups([cnf[i] for i in Cj])
        if grp is None:
            return None, f'not XOR at layer {len(layers) + 1}'
        base = len(eqs)
        eqs += grp
        # sparse Gauss-Jordan; row = [vars set, rhs, combination bitset]
        rows = [[set(vs), rhs, 1 << (base + k)] for k, (vs, rhs) in enumerate(grp)]
        rocc = defaultdict(set)
        for ri, r in enumerate(rows):
            for v in r[0]:
                rocc[v].add(ri)
        pivot_of, is_pivot = {}, set()

        def eliminate(v, pr):
            for ri in list(rocc[v]):
                if ri == pr:
                    continue
                r, p = rows[ri], rows[pr]
                for u in p[0]:
                    if u in r[0]:
                        r[0].discard(u)
                        rocc[u].discard(ri)
                    else:
                        r[0].add(u)
                        rocc[u].add(ri)
                r[1] ^= p[1]
                r[2] ^= p[2]
        for o in nB:
            cand = [ri for ri in rocc[o] if ri not in is_pivot]
            if not cand:
                return None, f'output without equation at layer {len(layers) + 1}'
            pr = min(cand, key=lambda ri: len(rows[ri][0]))
            pivot_of[o] = pr
            is_pivot.add(pr)
            eliminate(o, pr)
        for v in sorted(private, key=lambda v: (len(rocc[v]), v)):
            cand = [ri for ri in rocc[v] if ri not in is_pivot]
            if not cand:
                continue                                  # free: a control
            pr = min(cand, key=lambda ri: len(rows[ri][0]))
            pivot_of[v] = pr
            is_pivot.add(pr)
            eliminate(v, pr)
        if any(rows[ri][0] or rows[ri][1] for ri in range(len(rows)) if ri not in is_pivot):
            return None, f'leftover constraint at layer {len(layers) + 1}'
        ctrl = sorted(v for v in private if v not in pivot_of)
        bpos = {v: i for i, v in enumerate(B)}
        cpos = {v: i for i, v in enumerate(ctrl)}
        M, G, r, comb = [], [], 0, []
        for i, o in enumerate(nB):
            row = rows[pivot_of[o]]
            rest = row[0] - {o}
            if not rest <= Bs | set(ctrl):
                return None, f'output row not over inputs / controls at layer {len(layers) + 1}'
            M.append(sum(1 << bpos[v] for v in rest if v in bpos))
            G.append(sum(1 << cpos[v] for v in rest if v in cpos))
            r |= row[1] << i
            comb.append(row[2])
        priv = {v: rows[pivot_of[v]] for v in private if v in pivot_of}
        layers.append(dict(B=B, nB=nB, ctrl=ctrl, M=M, G=G, r=r, comb=comb, priv=priv))
        consumed |= Cj
        B = nB
    rest = [cnf[i] for i in range(len(cnf)) if i not in consumed]
    if not layers or any(not {abs(l) for l in c} <= set(B) for c in rest):
        return None, 'remainder'
    return dict(s=s, p0=p0, layers=layers, B=B, eqs=eqs, unit_eq=unit_eq, end=rest), 'ok'


def matvec(M, x):
    """M as list of row ints (row i: input mask), x int -> int."""
    return sum(1 << i for i, m in enumerate(M) if bin(m & x).count('1') & 1)


def span_basis(vecs):
    piv = {}
    for v in vecs:
        for p, b in piv.items():
            if v >> p & 1:
                v ^= b
        if v:
            p = v.bit_length() - 1
            for q in list(piv):
                if piv[q] >> p & 1:
                    piv[q] ^= v
            piv[p] = v
    return piv


def decide(rec):
    s, layers = rec['s'], rec['layers']
    p, D = rec['p0'], []
    trace = []
    for L in layers:
        p = matvec(L['M'], p) ^ L['r']
        cols = [sum(1 << i for i, g in enumerate(L['G']) if g >> k & 1) for k in range(len(L['ctrl']))]
        D = list(span_basis([matvec(L['M'], d) for d in D] + cols).values())
        trace.append((p, list(D)))
    piv = span_basis(D)
    free = [b for b in piv.values()]
    if len(free) > 20:
        return 'declined', 'space too large'
    Bt = rec['B']
    pos = {v: i for i, v in enumerate(Bt)}
    full = {sum(1 << pos[abs(l)] for l in c if l < 0) for c in rec['end'] if len(c) == s}
    narrow = [c for c in rec['end'] if len(c) != s]
    pts = [p]
    for b in free:
        pts += [x ^ b for x in pts]
    w = next((x for x in pts if x not in full and not any(all(((x >> pos[abs(l)]) & 1) != (l > 0) for l in c) for c in narrow)), None)
    if w is not None:
        return 'SAT', model(rec, w)
    # UNSAT: h in D_t-perp
    Hp = perp(list(piv.values()), s)
    derived = []
    for h in Hp:
        idx = 0
        hj = h
        for L in reversed(layers):
            for i in range(s):
                if hj >> i & 1:
                    idx ^= L['comb'][i]
            hj = sum(1 << k for k in range(s) if bin(sum(1 << i for i in range(s) if (L['M'][i] >> k) & 1) & hj).count('1') & 1)
        lst = [k for k in range(idx.bit_length()) if idx >> k & 1]
        lst += [rec['unit_eq'][v] for i, v in enumerate(layers[0]['B']) if hj >> i & 1]
        derived.append(lst)
    cert = dict(format='oracle-cert-14', kind='gf2_cover', eqs=[[vs, rhs] for vs, rhs in rec['eqs']], derived=derived, X=Bt)
    return 'UNSAT', cert


def perp(basis, s):
    """basis of {h : h . d = 0 for d in basis}."""
    rows = span_basis(basis)                       # pivot -> row, reduced
    pivots = set(rows)
    out = []
    for f in range(s):
        if f in pivots:
            continue
        h = 1 << f
        for p, row in rows.items():
            if row >> f & 1:
                h |= 1 << p
        out.append(h)
    return out


def model(rec, w):
    """controls with x_t = w, then all variables forward."""
    s, layers = rec['s'], rec['layers']
    # x_t = P p0 + sum_j T_j (G_j u_j + r_j) where T_j = M_t .. M_(j+1); unknowns: all control bits
    cols, const = [], rec['p0']
    for L in layers:
        const = matvec(L['M'], const) ^ L['r']
        cols = [matvec(L['M'], c) for c in cols] + [sum(1 << i for i, g in enumerate(L['G']) if g >> k & 1) for k in range(len(L['ctrl']))]
    target = w ^ const
    # solve sum_k u_k cols[k] = target over GF(2)
    piv = {}
    for k, c in enumerate(cols):
        comb = 1 << k
        for p in sorted(piv, reverse=True):
            b, cb = piv[p]
            if c >> p & 1:
                c ^= b
                comb ^= cb
        if c:
            piv[c.bit_length() - 1] = (c, comb)
    u, x = 0, target
    for p in sorted(piv, reverse=True):
        b, cb = piv[p]
        if x >> p & 1:
            x ^= b
            u ^= cb
    if x:
        return None
    val = {v: bool(rec['p0'] >> i & 1) for i, v in enumerate(layers[0]['B'])}
    k = 0
    for L in layers:
        for v in L['ctrl']:
            val[v] = bool(u >> k & 1)
            k += 1
        for v, row in L['priv'].items():
            val[v] = bool(row[1] ^ (sum(val[u2] for u2 in row[0] if u2 != v) & 1))
        x_prev = sum(1 << i for i, v in enumerate(L['B']) if val[v])
        uj = sum(1 << i for i, v in enumerate(L['ctrl']) if val[v])
        for i, o in enumerate(L['nB']):
            val[o] = bool((bin(L['M'][i] & x_prev).count('1') + bin(L['G'][i] & uj).count('1') + (L['r'] >> i & 1)) & 1)
    return val


def check(cnf, verdict, ev):
    if verdict == 'SAT':
        return ev is not None and all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    return V14.check_cover([tuple(c) for c in cnf], ev)[0]


# ---------------------------------------------------------------- panel

def instances():
    return [dict(s=s, d=d, t=2 * s, seed=f'ak2:panel:{s}:{d}:{k}', tag=tag)
            for s in (20, 24, 28, 32) for d in (8, 10, 12) for k in (0, 1) for tag in ('unsat', 'sat')]


def arm(name, cnf):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    info = {}

    def go():
        if name == 'linear':
            rec, why = recognize(cnf)
            if rec is None:
                return 'declined', why
            v, ev = decide(rec)
            if v not in ('SAT', 'UNSAT'):
                return v, ev
            info['cert'] = ev if v == 'UNSAT' else None
            return v, check(cnf, v, ev)
        st, ev = V89.cdcl([list(c) for c in cnf], Counter())
        if st == 'SAT':
            return st, all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf)
        if st == 'UNSAT':
            return st, bool(VRA.check_rup([list(c) for c in cnf], ev)[0])
        return st, None
    t0 = time.process_time()
    try:
        res = V93.run_slice(go, CAP)
    except (V93.Slice, TimeoutError):
        res = None
    except Exception as e:                       # noqa: BLE001
        return dict(result=f'error {type(e).__name__}: {e}', cpu=round(time.process_time() - t0, 3)), info
    cpu = round(time.process_time() - t0, 3)
    if res is None:
        return dict(result='timeout', cpu=cpu), info
    v, ok = res
    if v in ('SAT', 'UNSAT'):
        return dict(result=v if ok else f'{v}_unchecked', cpu=cpu), info
    return dict(result=v, reason=str(ok), cpu=cpu), info


def write(cnf, cert, base):
    nv = max(abs(l) for c in cnf for l in c)
    raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    Path(str(base) + '.cnf').write_bytes(raw)
    Path(str(base) + '.cert.json').write_text(json.dumps(dict(cert, cnf_sha256=hashlib.sha256(raw).hexdigest())))
    return str(base) + '.cert.json'


def one(it):
    cnf = build(it)
    row = dict(it, clauses=len(cnf))
    r, info = arm('linear', cnf)
    row['linear'] = r
    if info.get('cert') is not None:
        cert = info['cert']
        row['eqs'], row['derived'] = len(cert['eqs']), len(cert['derived'])
        row['derived_terms'] = sum(map(len, cert['derived']))
        path = write(cnf, cert, Path(os.environ['AK2_TMP']) / f"{it['seed'].replace(':', '_')}_{it['tag']}")
        t0 = time.time()
        p = subprocess.run([sys.executable, 'verifier/verify_certificate_v14.py', path], capture_output=True, text=True)
        row['v14_cli'] = p.stdout.strip()[:100]
        row['v14_cli_wall'] = round(time.time() - t0, 2)
    r, _ = arm('cdcl', cnf)
    row['cdcl'] = r
    print(json.dumps(row), flush=True)
    return row


def tamper(it):
    cnf = build(it)
    rec, _ = recognize(cnf)
    _, cert = decide(rec)
    cl = [tuple(c) for c in cnf]
    out = {}
    c2 = json.loads(json.dumps(cert)); c2['derived'][0] = c2['derived'][0][1:]
    out['derived_index_dropped'] = V14.check_cover(cl, c2)
    c2 = json.loads(json.dumps(cert)); k = c2['derived'][0][0]; c2['eqs'][k][1] ^= 1
    out['equation_rhs_flipped'] = V14.check_cover(cl, c2)
    c2 = json.loads(json.dumps(cert)); c2['derived'] = c2['derived'][1:]
    out['one_derived_equation_removed'] = V14.check_cover(cl, c2)
    end = [i for i, c in enumerate(cl) if len(c) == it['s']]
    out['end_clause_removed_from_source'] = V14.check_cover(cl[:end[0]] + cl[end[0] + 1:], cert)
    return {k: [bool(v[0]), v[1]] for k, v in out.items()}


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ['AK2_TMP'] = work
    Path(work).mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, instances(), chunksize=1)
    truth = lambda r: r['tag'].upper()
    summ = dict(instances=len(rows), load=os.getloadavg())
    for a in ('linear', 'cdcl'):
        summ[a] = dict(correct=sum(r[a]['result'] == truth(r) for r in rows),
                       wrong=sum(r[a]['result'] in ('SAT', 'UNSAT') and r[a]['result'] != truth(r) for r in rows),
                       outcomes=dict(Counter(f"{r['tag']}:{r[a]['result']}" for r in rows)),
                       max_cpu=max(r[a]['cpu'] for r in rows), cpu=round(sum(r[a]['cpu'] for r in rows), 1))
    summ['v14_cli'] = dict(Counter(r.get('v14_cli') for r in rows if 'v14_cli' in r))
    summ['tamper'] = tamper(dict(s=20, d=8, t=40, seed='ak2:panel:20:8:0', tag='unsat'))
    summ['by_size'] = {f"s{s}_d{d}": dict(
        linear=[f"{r['tag']} {r['linear']['result']} {r['linear']['cpu']}" for r in rows if (r['s'], r['d']) == (s, d)],
        cdcl=[f"{r['tag']} {r['cdcl']['result']} {r['cdcl']['cpu']}" for r in rows if (r['s'], r['d']) == (s, d)],
        derived_terms=max((r.get('derived_terms') or 0) for r in rows if (r['s'], r['d']) == (s, d)))
        for s, d in sorted({(r['s'], r['d']) for r in rows})}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/ak2')
