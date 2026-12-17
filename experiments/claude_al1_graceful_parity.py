"""AL1: Rosa's parity argument for graceful cycles as a v13 extended-RUP certificate (all n = 1, 2 mod 4).

Source: AK12's encoding (experiments.claude_ak12_graceful_cycles.graceful_cycle(n)): x(v, a) vertex labels a in 0..n
(EO per vertex, AMO per label), y(e, d) edge labels d in 1..n (EO per edge and per label), channel
(-x(u,a) v -x(v,b) v y(e,|a-b|)). Odd labels O = {1, 3, ..}, m = |O| = ceil(n / 2); UNSAT iff m is odd.
Argument (Rosa): P(v) = parity of v's label, Q(e) = parity of e's label. (1) Q(e) = P(u) + P(v) for e = (u, v); (2) summed
around the cycle the Q(e) cancel: sum_e Q(e) = 0; (3) sum_e Q(e) counts the edges with odd labels = m (edge labels are a
bijection onto 1..n). m odd contradicts (2).
Certificate (definitions + RUP lines; every line is checked by an internal RUP engine while it is generated, and the whole
certificate by verifier v13):
  P(v)       = OR of x(v, a), a odd                                         (one definition per vertex)
  O(e, k)    = O(e, k-1) OR y(e, o_k)       (OR chain over the odd labels; Q(e) = O(e, m))
  per edge   the four clauses of Q(e) + P(u) + P(v) = 0, each from helper lemmas (per odd d and per label a, as in the
             doc) that use the channel, AMO per edge and injectivity
  cycle      S_1 = Q(e_0); S_k = S_(k-1) XOR Q(e_(k-1)) (XOR from AND / OR definitions); facts S_k + P(0) + P(k) = 0
             derived by the case-split helper; finally the unit -S_n
  rows       R(e, k) = R(e, k-1) XOR y(e, o_k); lemmas -O(e, j) v -y(e, o_k) (j < k, from AMO) and R(e, k) <-> O(e, k)
  columns    C(d, j) = C(d, j-1) XOR y(e_j, d), V(d, j) = V(d, j-1) OR y(e_j, d); lemmas from AMO per label; C(d, n-1)
             <-> V(d, n-1), and V(d, n-1) by ALO per label -> unit C(d, n-1)
  grid       U(j, k) = U(j, k-1) XOR C(o_k, j-1) (sum over columns of the column partials after j rows) and T_j = sum of
             the first j rows' R(e, m); facts U(j+1, k) + U(j, k) + R(e_j, k) = 0 and T_j + U(j, m) = 0, derived by the
             case-split helper; at j = n: T_n = sum_d C(d, n-1) = m mod 2, and T_n = S_n (same sum of Q(e) = R(e, m),
             both orders reassociated by facts) -> contradiction
The case-split helper derive(C, splits): emit C if it is RUP; otherwise derive C v s and C v -s for the next split
variable s, then C (by resolution, which RUP accepts).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al1_graceful_parity [NMAX]
Written by Opus (Claude Opus 5.5) for todo.md task AL1.
"""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC        # noqa: E402
import verify_certificate_v13 as V13   # noqa: E402

OUT = Path('experiments/results/al1-graceful-parity')


class Builder:
    def __init__(self, cnf, top):
        self.eng = VC.RUP(VC.normalize([list(c) for c in cnf]))
        self.defs, self.proof, self.top = [], [], top
        self.count = Counter()
        self.part = 'misc'

    def define(self, op, lits):
        self.top += 1
        y = self.top
        self.defs.append([y, op, list(lits)])
        if op == 'and':
            cls = [[-y, l] for l in lits] + [[y] + [-l for l in lits]]
        else:
            cls = [[y, -l] for l in lits] + [[-y] + list(lits)]
        for c in cls:
            self.eng.add(c)
        return y

    def xor(self, a, b):
        t1 = self.define('or', [a, b])
        t2 = self.define('and', [a, b])
        return self.define('and', [t1, -t2])

    def emit(self, c, must=True):
        if must and not self.eng.implied(c):
            raise AssertionError(f'not RUP in {self.part}: {c}')
        self.proof.append(list(c))
        self.count[self.part] += 1
        if c:
            self.eng.add(list(c))

    def derive(self, c, splits):
        if self.eng.implied(c):
            self.emit(c, must=False)
            return
        if not splits:
            raise AssertionError(f'cannot derive in {self.part}: {c}')
        s, rest = splits[0], splits[1:]
        self.derive(c + [s], rest)
        self.derive(c + [-s], rest)
        self.emit(c)

    def fact(self, vs, parity, splits):
        """the XOR fact sum(vs) = parity (vs distinct variables): all violating assignments' clauses."""
        for bits in product((0, 1), repeat=len(vs)):
            if sum(bits) % 2 != parity:
                self.derive([-v if b else v for v, b in zip(vs, bits)], splits)


def certificate(n, cnf=None, xl=None, yl=None):
    """AK12's canonical source by default; with cnf / xl / yl (literal of vertex v label a, of edge e label d, edges
    e = (e, e + 1 mod n)) the same certificate over another presentation (AL10's route)."""
    import experiments.claude_ak12_graceful_cycles as AK12
    if cnf is None:
        cnf = AK12.graceful_cycle(n)
    L = n + 1
    x = xl or (lambda v, a: v * L + a + 1)
    y = yl or (lambda e, d: n * L + e * n + d)
    B = Builder(cnf, max(abs(l) for c in cnf for l in c))
    odd_l = [a for a in range(L) if a % 2]
    even_l = [a for a in range(L) if a % 2 == 0]
    O = [d for d in range(1, n + 1) if d % 2]
    m = len(O)
    edges = [(e, (e + 1) % n) for e in range(n)]
    P = [B.define('or', [x(v, a) for a in odd_l]) for v in range(n)]
    Och = []
    for e in range(n):
        ch = [B.define('or', [y(e, O[0])])]
        for k in range(1, m):
            ch.append(B.define('or', [ch[-1], y(e, O[k])]))
        Och.append(ch)
    Q = [Och[e][-1] for e in range(n)]
    # (1) per edge: Q(e) + P(u) + P(v) = 0
    B.part = 'edge'
    for e, (u, v) in enumerate(edges):
        q = Q[e]
        for d in O:                                         # (a) -Q v Pu v Pv
            for a in even_l:
                B.emit([-y(e, d), -x(u, a), P[v]])
            B.emit([-y(e, d), P[u], P[v]])
        B.emit([-q, P[u], P[v]])
        for a in odd_l:                                     # (b) Q v -Pu v Pv
            B.emit([q, -x(u, a), P[v]])
        B.emit([q, -P[u], P[v]])
        for b in odd_l:                                     # (c) Q v Pu v -Pv
            B.emit([q, -x(v, b), P[u]])
        B.emit([q, P[u], -P[v]])
        for d in O:                                         # (d) -Q v -Pu v -Pv
            for a in odd_l:
                B.emit([-y(e, d), -x(u, a), -P[v]])
            B.emit([-y(e, d), -P[u], -P[v]])
        B.emit([-q, -P[u], -P[v]])
    # (2) cycle: S[k] = Q(0) + .. + Q(k-1); S[k] + P(0) + P(k) = 0; S[n] = 0
    B.part = 'cycle'
    S = [None, Q[0]]
    for k in range(2, n + 1):
        S.append(B.xor(S[k - 1], Q[k - 1]))
        if k < n:
            B.fact([S[k], P[0], P[k]], 0, [P[k - 1], S[k - 1]])
        else:
            B.derive([-S[n]], [P[n - 1], P[0], S[n - 1]])
    # (3a) rows: Rp(e, k) = y(e, o_0) + .. + y(e, o_k) equals Och(e, k)
    B.part = 'rows'
    Rp = []
    for e in range(n):
        ch = [y(e, O[0])]
        B.fact([ch[0], Och[e][0]], 0, [])
        for k in range(1, m):
            for j in range(k):                              # -Och(e, j) v -y(e, o_k), from AMO per edge
                B.emit([-Och[e][j], -y(e, O[k])])
            ch.append(B.xor(ch[-1], y(e, O[k])))
            B.fact([ch[k], Och[e][k]], 0, [y(e, O[k]), ch[k - 1]])
        Rp.append(ch)
    # (3b) columns: Cc(d, j) = y(e_0, d) + .. + y(e_j, d) equals V(d, j) = OR; C(d, n-1) true by ALO per label
    B.part = 'columns'
    Cc = {}
    for d in O:
        c, V = [y(0, d)], [B.define('or', [y(0, d)])]
        B.fact([c[0], V[0]], 0, [])
        for j in range(1, n):
            for i in range(j):                              # -V(d, i) v -y(e_j, d), from AMO per label
                B.emit([-V[i], -y(j, d)])
            V.append(B.define('or', [V[-1], y(j, d)]))
            c.append(B.xor(c[-1], y(j, d)))
            B.fact([c[j], V[j]], 0, [y(j, d), c[j - 1]])
        B.emit([V[-1]])
        B.emit([c[-1]])
        Cc[d] = c
    # (3c) grid: U(j)[k] = Cc(o_0, j-1) + .. + Cc(o_k, j-1); invariant S[j] + U(j)[m-1] = 0
    B.part = 'grid'
    Uprev = Rp[0]                                           # U(1)[k] = y(e_0, o_0) + .. = row 0's prefix chain
    B.fact([S[1], Uprev[-1]], 0, [])
    for j in range(1, n):
        Ucur = [Cc[O[0]][j]]
        for k in range(1, m):
            Ucur.append(B.xor(Ucur[-1], Cc[O[k]][j]))
        R = Rp[j]
        B.part = 'grid_w0'
        B.fact([Ucur[0], Uprev[0], R[0]], 0, [])            # Cc(o_0, j) = Cc(o_0, j-1) + y(e_j, o_0)
        for k in range(1, m):
            B.part = 'grid_k'
            cc, cp, yy = Cc[O[k]][j], Cc[O[k]][j - 1], y(j, O[k])
            B.fact([Ucur[k], cc, Uprev[k - 1], R[k - 1]], 0, [Ucur[k - 1]])
            B.fact([Ucur[k], cc, Uprev[k], cp, R[k - 1]], 0, [Uprev[k - 1]])
            B.fact([Ucur[k], Uprev[k], yy, R[k - 1]], 0, [cc, cp])
            B.fact([Ucur[k], Uprev[k], R[k]], 0, [yy, R[k - 1]])
        B.part = 'grid_t'
        B.fact([S[j + 1], Ucur[-1]], 0, [S[j], Uprev[-1], R[-1]])
        Uprev = Ucur
    B.part = 'close'
    B.fact([S[n]], m % 2, [])                               # U(n) = sum of the units C(d, n-1) = m mod 2
    B.emit([])
    return cnf, B


def main(nmax):
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for n in range(5, nmax + 1):
        if n % 4 not in (1, 2):
            continue
        t0 = time.process_time()
        cnf, B = certificate(n)
        t1 = time.process_time()
        ok, why = V13.check_extended([tuple(c) for c in cnf], dict(defs=B.defs, proof=B.proof))
        t2 = time.process_time()
        r = dict(n=n, clauses=len(cnf), defs=len(B.defs), lines=len(B.proof), parts=dict(B.count), build_cpu=round(t1 - t0, 2),
                 check_cpu=round(t2 - t1, 2), verified=ok, reason=why)
        out.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=out, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
