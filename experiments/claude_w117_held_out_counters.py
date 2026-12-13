"""W117: W112's zero-unit prefix on held-out binary counters (held-out test, after W112 / X5).

W112's strongest step: at-most-k bounds every subterm, so all bits of weight >= t = bit_length(k) are 0 by units and
the counter reduces to t bits. Held-out counters (W87's gate style: xor2 / and2 half adders, xor3 / maj full adders;
V72's comparator on the root bits, at most k):
  chain   a left-deep adder chain: acc_1 = x_1, acc_j = acc_(j-1) + x_j, kept to bit_length(j) bits (the unbalanced
          extreme of X5's skewed trees; a first run without trimming carried every final carry upward, so widths grew
          linearly and holes quadratically: run-untrimmed.json)
  csa     a carry-save counter: the hole's bits are reduced column by column with full adders (3:2) and, when two bits
          remain in a column, a half adder, until one bit per weight is left (a Dadda / Wallace-style network)
Steps (W92's Emitter: every line is checked by the verifier's RUP engine while it is emitted):
  1  zero units: every live variable (a gate input or a root bit) of weight >= t, newest first, as a unit line (-x);
     RUP from the comparator and the gates' clauses because in a weight-preserving counter a live bit of weight
     w >= t would make the total > k (dangling outputs, e.g. a trimmed top carry, are true zeros but feed nothing,
     so they are not derivable top-down and are skipped: a first trimmed run that included them failed at once)
  2  value lemmas on the low t bits over the recovered partial sums, where a verifier counter aligns:
       chain: the verifier's sequential counter (at_least) has registers t[i][v - 1] = "at least v among the first
              i + 1 literals", exactly the chain's prefix sums acc_(i+1): lemmas (-t[i][v-1] v acc_(i+1)[:t] != u),
              u < v <= k + 1, branching on acc_i's low bits and x_(i+1); then the empty clause on the root's low bits
       csa:   no subterm of the network is a prefix or a balanced half of the hole's literals, so neither verifier
              counter aligns: the step is reported as not applicable (the failing step)
Certificates: oracle-cert-4 capacity_hall, hole 0's proof, other holes by refs (counter 'sequential' for the chain),
checked by verify_certificate_v4. Comparators on the same hole problems: W78's generic proof (sequential counter)
and V89 CDCL on the hole problem with the sequential counter (lines). k = 1, 2, 3; n = 8, 16, 32, 64.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w117_held_out_counters
Written by Opus (Claude Opus 5.5) for todo.md task W117.
"""
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w6_cold_union as W6
import experiments.claude_w92_adder_up_tree as W92

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/w117-held-out-counters')


class Net:
    """Gate builder that records every variable's weight and its creation order."""
    def __init__(self, fresh):
        self.fresh, self.out, self.weight, self.order, self.inputs = fresh, [], {}, [], set()

    def new(self, w):
        z = self.fresh()
        self.weight[z] = w
        self.order.append(z)
        return z

    def xor2(self, a, b, w):
        self.inputs.update((a, b))
        z = self.new(w)
        self.out.extend([(-a, -b, -z), (a, b, -z), (a, -b, z), (-a, b, z)])
        return z

    def and2(self, a, b, w):
        self.inputs.update((a, b))
        z = self.new(w + 1)
        self.out.extend([(-a, -b, z), (a, -z), (b, -z)])
        return z

    def xor3(self, a, b, c, w):
        self.inputs.update((a, b, c))
        z = self.new(w)
        for sa, sb, sc in product((1, -1), repeat=3):
            zval = ((sa > 0) + (sb > 0) + (sc > 0)) % 2
            self.out.append((-sa * a, -sb * b, -sc * c, z if zval else -z))
        return z

    def maj(self, a, b, c, w):
        self.inputs.update((a, b, c))
        z = self.new(w + 1)
        self.out.extend([(-a, -b, z), (-a, -c, z), (-b, -c, z), (a, b, -z), (a, c, -z), (b, c, -z)])
        return z

    def add(self, A, B):
        """Ripple add of bit lists A, B (LSB first), weights by position."""
        if len(A) < len(B):
            A, B = B, A
        S, carry = [], None
        for i in range(len(A)):
            b = B[i] if i < len(B) else None
            if b is None and carry is None:
                S.append(A[i])
                continue
            if b is None:
                s, carry = self.xor2(A[i], carry, i), self.and2(A[i], carry, i)
            elif carry is None:
                s, carry = self.xor2(A[i], b, i), self.and2(A[i], b, i)
            else:
                s, carry = self.xor3(A[i], b, carry, i), self.maj(A[i], b, carry, i)
            S.append(s)
        if carry is not None:
            S.append(carry)
        return S


def comparator(S, k):
    K = [(k >> i) & 1 for i in range(len(S))]
    out = []
    if k < 1 << len(S):
        for i in range(len(S)):
            if K[i] == 0:
                out.append(tuple([-S[i]] + [-S[j] for j in range(i + 1, len(S)) if K[j]] + [S[j] for j in range(i + 1, len(S)) if not K[j]]))
    return out


def chain(vs, k, fresh):
    net = Net(fresh)
    for v in vs:
        net.weight[v] = 0
    acc, prefixes = [vs[0]], [[vs[0]]]
    for j, x in enumerate(vs[1:], start=2):
        acc = net.add(acc, [x])
        acc = acc[:j.bit_length()]                   # a sum of j bits fits in bit_length(j) bits: the top carry stays
        prefixes.append(list(acc))                   # defined by its gate but is not carried upward (trimmed width)
    return net.out + comparator(acc, k), acc, net, prefixes


def csa(vs, k, fresh):
    net = Net(fresh)
    for v in vs:
        net.weight[v] = 0
    cols = {0: list(vs)}
    w = 0
    while w in cols:
        col = cols[w]
        while len(col) >= 3:
            a, b, c = col.pop(0), col.pop(0), col.pop(0)
            col.append(net.xor3(a, b, c, w))
            cols.setdefault(w + 1, []).append(net.maj(a, b, c, w))
        if len(col) == 2:
            a, b = col.pop(0), col.pop(0)
            col.append(net.xor2(a, b, w))
            cols.setdefault(w + 1, []).append(net.and2(a, b, w))
        w += 1
    S = [cols[i][0] for i in range(w)]
    return net.out + comparator(S, k), S, net, None


def proof(vs, local, k, enc, S, net, prefixes):
    c, t = k + 1, k.bit_length()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize([list(x) for x in local] + VC.at_least(list(vs), c, top)))
    t0 = time.process_time()
    try:
        live = net.inputs | set(S)                    # dangling outputs (a trimmed top carry) feed nothing: skipped
        for x in reversed(net.order):                 # step 1: zero units on live bits, newest first
            if net.weight[x] >= t and x in live:
                em.tree([-x], [])
    except AssertionError as e:
        return None, dict(failed_step='zero units', reason=str(e)[:80], units=len(em.lines))
    units = len(em.lines)
    if enc != 'chain':
        return None, dict(failed_step='value lemmas', reason='no verifier counter aligns with the network (no prefix or balanced subterm)',
                          units=units, units_cpu=round(time.process_time() - t0, 3))
    T = lambda i, j: top + i * c + j + 1             # verifier sequential counter: "at least j + 1 among x_0 .. x_i"
    try:
        for i in range(1, len(vs)):
            low = prefixes[i][:t]
            bits = list(prefixes[i - 1][:t]) + [vs[i]]
            for v in range(1, c + 1):
                for u in range(min(v, 1 << len(low))):
                    em.tree([-T(i, v - 1)] + [(-low[b] if (u >> b) & 1 else low[b]) for b in range(len(low))], bits)
        em.tree([], list(S[:t]))
    except AssertionError as e:
        return None, dict(failed_step='value lemmas', reason=str(e)[:80], units=units, lines=len(em.lines))
    return em.lines, dict(units=units, lines=len(em.lines), cpu=round(time.process_time() - t0, 3))


def instance(enc, k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, S, net, prefixes = (chain if enc == 'chain' else csa)(vs, k, fresh)
        holes.append((vs, [list(cl) for cl in local], S, net, prefixes))
    raw = [tuple(p) for p in pigeons] + [tuple(cl) for _, local, *_ in holes for cl in local]
    return raw, pigeons, holes


def main():
    import experiments.claude_w78_short_up_k as W78
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in ('chain', 'csa'):
        for k in (1, 2, 3):
            for n in (8, 16, 32, 64):
                raw, pigeons, holes = instance(enc, k, n)
                vs0, local0, S0, net0, pre0 = holes[0]
                t0 = time.process_time()
                pr, info = proof(vs0, local0, k, enc, S0, net0, pre0)
                build = round(time.process_time() - t0, 3)
                row = dict(enc=enc, k=k, n=n, m=len(vs0), hole_clauses=len(local0), build_cpu=build, **info)
                text = W6.dimacs([list(c) for c in raw]).encode()
                if pr is not None:
                    hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
                    hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, *_ in holes[1:]]
                    (d / 'r.cnf').write_bytes(text)
                    p = d / 'r.cert.json'
                    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), kind='capacity_hall', pigeons=pigeons, holes=hs)))
                    t1 = time.process_time()
                    ok, why = V4.verify(p)
                    row.update(verified=ok, verify_reason=why, verify_cpu=round(time.process_time() - t1, 3))
                top = max([abs(l) for cl in local0 for l in cl] + [abs(l) for l in vs0])
                prob = [tuple(cl) for cl in VC.normalize(local0 + VC.at_least(list(vs0), k + 1, top))]
                if n <= 32:
                    t1 = time.process_time()
                    try:
                        w78 = W78.proof(vs0, local0, k)
                        ok78, _ = VC.check_rup(VC.normalize(local0 + VC.at_least(list(vs0), k + 1, top)), w78)
                        row['w78'] = dict(lines=len(w78), ok=ok78, cpu=round(time.process_time() - t1, 3))
                    except Exception as e:
                        row['w78'] = dict(failed=repr(e)[:80], cpu=round(time.process_time() - t1, 3))
                    t1 = time.process_time()
                    st, cpr = V89.cdcl(prob, Counter())
                    row['cdcl'] = dict(status=st, lines=len(cpr) if st == 'UNSAT' else None, cpu=round(time.process_time() - t1, 3))
                rows.append(row)
                print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
