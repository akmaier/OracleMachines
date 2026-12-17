"""AD4: affine GF(2) chains -- generic CDCL vs a layered reachability rule (untouched family).

Generator (affine(s, d, t, R, seed)): a fixed affine map over GF(2)^s applied t times,
  x_0 = 0 (s units),  x_j = A x_(j-1) + c_j b   (j = 1 .. t, c_j a free control bit),
  end clauses not[x_t = r] for r in R.
A = P diag(C, D) P^-1 and b = P e_1, with C the companion matrix of a random degree-d polynomial with nonzero constant
term, D a random invertible (s - d) x (s - d) matrix, P a random invertible s x s matrix (all from `seed`), so A is
invertible and dense, and the Krylov space V = span(b, Ab, ...) has dimension exactly d. Reachable sets:
S_j = {sum_i c_i A^(j-i) b} = all of V once j >= d (|S_j| = 2^min(j, d)). The formula is SAT iff S_t is not a subset of
R. Siblings: UNSAT R = S_t; SAT R = S_t minus one point (drawn from `seed`).
Layer encoding (Tseitin XOR chains): bit i of x_j is the XOR of c_j (if b_i = 1) and x_(j-1)'s bits k with A[i][k] = 1,
in that order (c_j first, then the bits in a seeded random order); each partial sum is a fresh variable defined by the
four XOR clauses; the last partial sum is x_j bit i itself (one term: two equivalence clauses). Variables: x_j bit i =
j s + i + 1, c_j = (t + 1) s + j, partial sums numbered after all c's.

The rule (recognize / decide; frozen with this commit before the panel's seeds are drawn) uses no variable numbers,
signs or clause order:
  1. units -> x_0: B_0 = unit variables (s = |B_0|), S_0 = their forced value.
  2. layer j: C_j = unconsumed clauses that contain a variable of B_(j-1); Y = their other variables; the layer is C_j.
  3. control: the first variable y of Y (ascending input ID) occurring only in the layer such that for every v in S_(j-1)
     and e in {0, 1}, unit propagation of B_(j-1) = v, y = e on the layer assigns all of Y without conflict. (Any such
     y makes the layer's solutions over each v exactly the two propagated ones, so the image set is exact.)
  4. interface: B_j = the variables of Y occurring outside the layer, ascending ID; |B_j| = s, else decline.
  5. S_j = the propagated B_j values over S_(j-1) x {0, 1}.
  6. the unconsumed clauses after the last layer must be end clauses over exactly B_t (width s), else decline.
Decision: SAT iff some w in S_t is not excluded. Certificates in the input's literals:
  SAT    the path back from w, every layer's variables from its probe; checked on every clause
  UNSAT  verifier v11's oracle-cert-11 'adder_chain' certificate (a layered reachability certificate; nothing in it is
         adder-specific): X[j] = B_j as positive literals, C[j] = the layer's control, clause indices of the units
         (init), each layer's C_j and the end clauses (final); checked by verify_certificate_v11.check_chain.
  RUP    (decide_rup; size reported, checked only at small sizes) a plain RUP proof of the same reachability argument:
         per layer j and every dead prefix q of S_j (a shortest prefix of x_j, in B_j's order, with no extension in S_j),
         a tree over the live prefixes p of S_(j-1) (leaves first): not[x_j | q] or not[x_(j-1) | p]; a leaf
         (p = v in S_(j-1)) is emitted alone if propagation of x_j|q, x_(j-1) = v on the layer conflicts, else after its
         two control-split lines (with y, with -y); an inner node follows from its two children (a live child's line, a
         dead child's lemma from layer j - 1, or the units at j = 1); the root is not[x_j | q]. Finally a tree over the
         live prefixes of S_t closes every full value (end clause) and dead prefix (lemma) down to the empty clause.
         Lines: about sum_j |dead(S_j)| x |live(S_(j-1))| + |live(S_t)| (rup_lines).
Models are checked by clause evaluation.
Arms (panel, one 10 s CPU slice each via V93.run_slice, decision and certificate check inside the slice):
  rule   recognize + decide + v11 check_chain (UNSAT) / clause evaluation (SAT)
  cdcl   V89 CDCL + verify_rup_array.check_rup of its proof (UNSAT) / clause evaluation (SAT)
Panel (frozen here): s in 4, 6, 8, 10, 12, 14, 16; d in 2, 4, 6 (d < s); t = 2s; seeds 'ad4:panel:s:d:k' for k = 0, 1;
both siblings; each formula under a signed permutation and clause shuffle (AB3.signed_perm, seed 'ad4:perm:<seed>:<tag>').
Reported per size: both arms' result and CPU, the RUP-proof size the same argument would need, and the smallest s
where CDCL fails a sibling; the rule's UNSAT certificates are also replayed through v11's CLI (outside the clock).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad4_affine_chain [pilot | panel]
Written by Opus (Claude Opus 5.5) for todo.md task AD4.
"""
from collections import Counter, defaultdict
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_certificate_v11 as V11   # noqa: E402
import verify_rup_array as VRA   # noqa: E402

OUT = Path('experiments/results/ad4-affine-chain')
CAP = 10.0


# ---------------------------------------------------------------- generator

def _matmul(X, Y):
    n, m = len(X), len(Y[0])
    return [[sum(X[i][k] & Y[k][j] for k in range(len(Y))) & 1 for j in range(m)] for i in range(n)]


def _inv(M):
    n = len(M)
    a = [row[:] + [int(i == j) for j in range(n)] for i, row in enumerate(M)]
    for col in range(n):
        piv = next((r for r in range(col, n) if a[r][col]), None)
        if piv is None:
            return None
        a[col], a[piv] = a[piv], a[col]
        for r in range(n):
            if r != col and a[r][col]:
                a[r] = [x ^ y for x, y in zip(a[r], a[col])]
    return [row[n:] for row in a]


def _rand_inv(n, rng):
    while True:
        M = [[rng.randint(0, 1) for _ in range(n)] for _ in range(n)]
        if _inv(M) is not None:
            return M


def affine_map(s, d, seed):
    """(A, b) with A invertible and dim span(b, Ab, ..) = d."""
    rng = random.Random(f'ad4:map:{seed}')
    poly = [1] + [rng.randint(0, 1) for _ in range(d - 1)]       # coefficients a_0 .. a_(d-1); a_0 = 1
    C = [[0] * d for _ in range(d)]
    for i in range(1, d):
        C[i][i - 1] = 1
    for i in range(d):
        C[i][d - 1] = poly[i]
    D = _rand_inv(s - d, rng) if s > d else []
    Ap = [[0] * s for _ in range(s)]
    for i in range(d):
        for j in range(d):
            Ap[i][j] = C[i][j]
    for i in range(s - d):
        for j in range(s - d):
            Ap[d + i][d + j] = D[i][j]
    P = _rand_inv(s, rng)
    A = _matmul(_matmul(P, Ap), _inv(P))
    b = [P[i][0] for i in range(s)]
    return A, b


def apply(A, b, v, e):
    s = len(A)
    w = 0
    for i in range(s):
        bit = e & b[i]
        for k in range(s):
            if A[i][k]:
                bit ^= (v >> k) & 1
        w |= bit << i
    return w


def reach(A, b, t):
    S = {0}
    for _ in range(t):
        S = {apply(A, b, v, e) for v in S for e in (0, 1)}
    return S


def affine(s, d, t, R, seed):
    A, b = affine_map(s, d, seed)
    rng = random.Random(f'ad4:order:{seed}')
    x = lambda j, i: j * s + i + 1
    c = lambda j: (t + 1) * s + j
    nxt = [(t + 1) * s + t + 1]
    cnf = [(-x(0, i),) for i in range(s)]

    def xor3(p, q, r):                       # r = p xor q
        return [(-p, -q, -r), (p, q, -r), (p, -q, r), (-p, q, r)]

    for j in range(1, t + 1):
        for i in range(s):
            terms = [x(j - 1, k) for k in range(s) if A[i][k]]
            rng.shuffle(terms)
            if b[i]:
                terms = [c(j)] + terms
            out = x(j, i)
            if len(terms) == 1:
                cnf += [(-terms[0], out), (terms[0], -out)]
                continue
            acc = terms[0]
            for k, term in enumerate(terms[1:]):
                if k == len(terms) - 2:
                    r = out
                else:
                    r = nxt[0]
                    nxt[0] += 1
                cnf += xor3(acc, term, r)
                acc = r
    for r in sorted(R):
        cnf.append(tuple((-x(t, i) if (r >> i) & 1 else x(t, i)) for i in range(s)))
    return cnf


def siblings(s, d, t, seed):
    A, b = affine_map(s, d, seed)
    St = reach(A, b, t)
    drop = random.Random(f'ad4:drop:{seed}').choice(sorted(St))
    return {'unsat': sorted(St), 'sat': sorted(St - {drop})}


# ---------------------------------------------------------------- rule

def make_prop(clauses):
    occ = defaultdict(list)
    for ci, cl in enumerate(clauses):
        for l in cl:
            occ[abs(l)].append(ci)

    def prop(A):
        A = dict(A)
        q = list(A)
        while q:
            v = q.pop()
            for ci in occ[v]:
                un, n = None, 0
                for l in clauses[ci]:
                    a = A.get(abs(l))
                    if a is None:
                        un = l
                        n += 1
                        if n > 1:
                            break
                    elif a == (l > 0):
                        n = -1
                        break
                if n == 0:
                    return None
                if n == 1:
                    A[abs(un)] = un > 0
                    q.append(abs(un))
        return A
    return prop


def assign(B, v):
    return {var: bool((v >> i) & 1) for i, var in enumerate(B)}


def neq(B, v, k=None):
    k = len(B) if k is None else k
    return [(-var if (v >> i) & 1 else var) for i, var in enumerate(B[:k])]


def recognize(cnf):
    cnf = [tuple(c) for c in cnf]
    units = [c[0] for c in cnf if len(c) == 1]
    if not units or len({abs(u) for u in units}) != len(units):
        return None, 'units'
    B = sorted(abs(u) for u in units)
    s = len(B)
    S = {sum(1 << i for i, var in enumerate(B) if var in units)}
    consumed = {i for i, c in enumerate(cnf) if len(c) == 1}
    occ = defaultdict(set)
    for i, c in enumerate(cnf):
        for l in c:
            occ[abs(l)].add(i)
    layers = []
    init = sorted(consumed)
    while True:
        Bs = set(B)
        Cj = {i for v in B for i in occ[v] if i not in consumed}
        if all(len(cnf[i]) == s and {abs(l) for l in cnf[i]} == Bs for i in Cj):
            break                                                # only end clauses left on B
        Cj = {i for i in Cj if any(abs(l) not in Bs for l in cnf[i])}
        Y = {abs(l) for i in Cj for l in cnf[i]} - Bs
        clauses = [cnf[i] for i in sorted(Cj)]
        prop = make_prop(clauses)
        inside = lambda v: occ[v] <= Cj
        cv = None
        for y in sorted(v for v in Y if inside(v)):
            ok = True
            for v in sorted(S):
                for e in (False, True):
                    A = assign(B, v)
                    A[y] = e
                    r = prop(A)
                    if r is None or len(r) != len(B) + len(Y):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                cv = y
                break
        if cv is None:
            return None, f'control at layer {len(layers) + 1}'
        nB = sorted(v for v in Y if not inside(v))
        if len(nB) != s:
            return None, f'interface at layer {len(layers) + 1}: {len(nB)} variables'
        trans = {}
        for v in S:
            for e in (0, 1):
                A = assign(B, v)
                A[cv] = bool(e)
                r = prop(A)
                trans[(v, e)] = (sum(1 << i for i, var in enumerate(nB) if r[var]), r)
        layers.append(dict(B=B, c=cv, nB=nB, clauses=clauses, idx=sorted(Cj), S=S, trans=trans, prop=prop))
        consumed |= Cj
        B, S = nB, {w for w, _ in trans.values()}
    rest = [cnf[i] for i in range(len(cnf)) if i not in consumed]
    if not layers or any(len(c) != s or {abs(l) for l in c} != set(B) for c in rest):
        return None, 'remainder'
    R = {sum(1 << i for i, var in enumerate(B) if -var in c) for c in rest}
    final = [i for i in range(len(cnf)) if i not in consumed]
    return dict(s=s, t=len(layers), layers=layers, B=B, S=S, R=R, init=init, final=final), 'ok'


def trie(S, s):
    """live prefixes (k, p) of S, longest first; dead prefixes: shortest prefixes with no extension in S."""
    live = {(k, v & ((1 << k) - 1)) for v in S for k in range(s + 1)}
    dead = sorted((k + 1, p | (bit << k)) for k, p in live if k < s for bit in (0, 1) if (k + 1, p | (bit << k)) not in live)
    return sorted(live, key=lambda kp: (-kp[0], kp[1])), dead


def decide(rec):
    s, layers, Bt, St, R = rec['s'], rec['layers'], rec['B'], rec['S'], rec['R']
    free = sorted(St - R)
    if free:
        w = free[0]
        model = {}
        for L in reversed(layers):
            v, e = next((v, e) for (v, e), (w2, _) in sorted(L['trans'].items()) if w2 == w)
            model.update(L['trans'][(v, e)][1])
            w = v
        return 'SAT', model
    cert = dict(format='oracle-cert-11', kind='adder_chain', s=s, t=len(layers),
                X=[L['B'] for L in layers] + [Bt], C=[L['c'] for L in layers],
                init=rec['init'], layer=[L['idx'] for L in layers], final=rec['final'])
    return 'UNSAT', cert


def rup_lines(rec):
    """Lines decide_rup would emit (without the control-split leaves), computed from the tries."""
    s, layers = rec['s'], rec['layers']
    n = 0
    for L in layers:
        live_prev, _ = trie(L['S'], s)
        _, dead = trie({w for w, _ in L['trans'].values()}, s)
        n += len(dead) * len(live_prev)
    return n + sum(1 for k, _ in trie(rec['S'], s)[0] if k < s)


def decide_rup(rec):
    s, layers, Bt, St = rec['s'], rec['layers'], rec['B'], rec['S']
    lines = []
    for L in layers:
        B, nB, Sprev, cv, prop = L['B'], L['nB'], L['S'], L['c'], L['prop']
        Snext = {w for w, _ in L['trans'].values()}
        live_prev, _ = trie(Sprev, s)
        _, dead = trie(Snext, s)
        for k, q in dead:
            head = neq(nB, q, k)
            for kp, p in live_prev:
                if kp == s:
                    A = {abs(l): l < 0 for l in head}            # x_j | q assumed (the clause's literals false)
                    A.update(assign(B, p))
                    if prop(A) is not None:
                        lines.append(head + neq(B, p) + [cv])
                        lines.append(head + neq(B, p) + [-cv])
                lines.append(head + neq(B, p, kp))
    live_t, _ = trie(St, s)
    for k, p in live_t:
        if k < s:
            lines.append(neq(Bt, p, k))
    return 'UNSAT', lines


def check(cnf, verdict, ev):
    """SAT: clause evaluation; UNSAT: a dict is a v11 certificate, a list a RUP proof (verify_certificate.check_rup)."""
    if verdict == 'SAT':
        return all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf)
    if isinstance(ev, dict):
        return V11.check_chain([tuple(c) for c in cnf], ev)[0]
    ok, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), ev)
    return bool(ok)


# ---------------------------------------------------------------- panel

def instances():
    out = []
    for s in (4, 6, 8, 10, 12, 14, 16):
        for d in (2, 4, 6):
            if d >= s:
                continue
            for k in (0, 1):
                for tag in ('unsat', 'sat'):
                    out.append(dict(s=s, d=d, t=2 * s, seed=f'ad4:panel:{s}:{d}:{k}', tag=tag))
    return out


def build(it):
    import experiments.claude_ab3_signed_recovery as AB3
    R = siblings(it['s'], it['d'], it['t'], it['seed'])[it['tag']]
    return AB3.signed_perm(affine(it['s'], it['d'], it['t'], R, it['seed']), f"ad4:perm:{it['seed']}:{it['tag']}")


def arm(name, cnf):
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    info = {}

    def go():
        if name == 'rule':
            rec, why = recognize(cnf)
            if rec is None:
                return 'declined', why
            info['rec'] = rec
            v, ev = decide(rec)
            info['cert'] = ev if v == 'UNSAT' else None
            return v, check(cnf, v, ev)
        st, ev = V89.cdcl([list(c) for c in cnf], Counter())
        if st == 'SAT':
            return st, check(cnf, st, ev)
        if st == 'UNSAT':
            info['proof_lines'] = len(ev)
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
    return dict(result=v, reason=ok, cpu=cpu), info


def one(it):
    cnf = build(it)
    row = dict(it, clauses=len(cnf), vars=max(abs(l) for c in cnf for l in c))
    r, info = arm('rule', cnf)
    row['rule'] = r
    row['rup_lines'] = rup_lines(info['rec']) if info.get('rec') else None        # outside the clock
    if info.get('cert') is not None:                                   # replay through v11's CLI, outside the clock
        import hashlib
        import subprocess
        tmp = Path(os.environ.get('AD4_TMP', '/tmp')) / f"{it['seed'].replace(':', '_')}_{it['tag']}"
        text = ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)
        raw = (f"p cnf {row['vars']} {len(cnf)}\n" + text).encode()
        tmp.with_suffix('.cnf').write_bytes(raw)
        cert = dict(info['cert'], cnf_sha256=hashlib.sha256(raw).hexdigest())
        tmp.with_suffix('.cert.json').write_text(json.dumps(cert))
        p = subprocess.run([sys.executable, 'verifier/verify_certificate_v11.py', str(tmp) + '.cert.json'], capture_output=True, text=True)
        row['v11_cli'] = p.stdout.strip().splitlines()[-1][:120] if p.stdout.strip() else p.stderr.strip()[-120:]
    r, info = arm('cdcl', cnf)
    row['cdcl'] = r
    row['cdcl_proof_lines'] = info.get('proof_lines')
    print(json.dumps(row), flush=True)
    return row


def panel():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, instances(), chunksize=1)
    truth = lambda r: r['tag'].upper()
    summ = dict(instances=len(rows), load=os.getloadavg())
    for a in ('rule', 'cdcl'):
        summ[a] = dict(correct=sum(r[a]['result'] == truth(r) for r in rows),
                       wrong=sum(r[a]['result'] in ('SAT', 'UNSAT') and r[a]['result'] != truth(r) for r in rows),
                       outcomes=dict(Counter(r[a]['result'] for r in rows)),
                       cpu=round(sum(r[a]['cpu'] for r in rows), 1))
    summ['v11_cli_accepts'] = sum('ACCEPT' in str(r.get('v11_cli', '')).upper() or '"verified": true' in str(r.get('v11_cli', '')) for r in rows if 'v11_cli' in r)
    summ['v11_cli_runs'] = sum('v11_cli' in r for r in rows)
    fails = sorted({r['s'] for r in rows if r['cdcl']['result'] != truth(r)})
    summ['cdcl_first_fail_s'] = fails[0] if fails else None
    summ['by_size'] = {f"s{s}_d{d}": dict(
        rule=[r['rule']['result'] + f" {r['rule']['cpu']}" for r in rows if (r['s'], r['d']) == (s, d)],
        cdcl=[r['cdcl']['result'] + f" {r['cdcl']['cpu']}" for r in rows if (r['s'], r['d']) == (s, d)],
        rup_lines=max((r['rup_lines'] or 0) for r in rows if (r['s'], r['d']) == (s, d)))
        for s, d in sorted({(r['s'], r['d']) for r in rows})}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    panel()
