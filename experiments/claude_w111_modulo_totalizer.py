"""W111: the tree counter on a held-out tree encoding, the modulo totalizer.

W97: balanced-tree encodings align with the verifier's `tree` counter, so
each node lemma is directly RUP (W90 / W93: totalizer). Held out here: the
modulo totalizer (Ogawa, Liu, Hasegawa, Koshimura, Fujita 2013), same
balanced split as the verifier, but its node registers are a remainder
r_N[1..p-1] ("count mod p >= s") and a quotient q_N[1..] ("count div p >= x")
with a carry c_N, not a unary count. Node clauses (i, j < p; x, y >= 0;
index 0 literals are true and omitted):
  i + j <  p:  (-a_i v -b_j v c_N v r_N[i + j])
  i + j >= p:  (-a_i v -b_j v c_N),  (-a_i v -b_j v r_N[i + j - p])
               (-qa_x v -qb_y v q_N[x + y]),  (-c_N v -qa_x v -qb_y v q_N[x + y + 1])
Leaves: r = [x], no quotient. Root, at most k with k + 1 = a p + b:
(-q[a + 1]) and (-q[a] v -r[b]) (b = 0: (-q[a])). Correctness is checked by
brute force for m <= 9 (SAT with the leaves fixed iff count <= k).
Lemmas (W92's emitter, branching on the children's registers, then c_N):
for v = a p + b <= k + 1,  (-R_N[v] v q_N[a])  if a >= 1,
                           (-R_N[v] v r_N[b] v q_N[a + 1])  if b >= 1.
Comparator: W78's generic proof (sequential counter) on the same bytes.
p = 2 (k = 2, 3) and p = 3 (k = 3); n = 8 .. 128; standalone verifier.

Run from the repository root: python3 -m experiments.claude_w111_modulo_totalizer
Written by Opus (Claude Opus 5.5) for todo.md task W111.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w78_short_up_k as W78
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w92_adder_up_tree as W92

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w111-modulo-totalizer')


def mto(vs, k, p, fresh, ceil=False):
    """Modulo totalizer at-most-k over vs; returns clauses and per-range (r, q, c). ceil: the left child gets
    the larger half (W113's misaligned split; the verifier's tree gives it the smaller)."""
    a_cap = (k + 1) // p + 1
    out, regs = [], {}

    def lit(v, i):
        return None if i == 0 else v[i - 1]

    def build(lo, hi):
        if hi - lo == 1:
            regs[(lo, hi)] = ([vs[lo]], [], None)
            return regs[(lo, hi)]
        mid = lo + (hi - lo + ceil) // 2
        (ra, qa, _), (rb, qb, _) = build(lo, mid), build(mid, hi)
        r = [fresh() for _ in range(min(p - 1, hi - lo))]
        c = fresh() if len(ra) + len(rb) >= p else None
        q = [fresh() for _ in range(min(len(qa) + len(qb) + (c is not None), a_cap))]   # c may be set without a carry
        cl = lambda *ls: out.append(tuple(l for l in ls if l is not None))
        for i in range(len(ra) + 1):
            for j in range(len(rb) + 1):
                s = i + j
                if s == 0:
                    continue
                na, nb = (-ra[i - 1] if i else None), (-rb[j - 1] if j else None)
                if s < p:
                    if s <= len(r):
                        cl(na, nb, c, r[s - 1])
                else:
                    cl(na, nb, c)
                    if s - p >= 1:
                        cl(na, nb, r[s - p - 1])
        for x in range(len(qa) + 1):
            for y in range(len(qb) + 1):
                nx, ny = (-qa[x - 1] if x else None), (-qb[y - 1] if y else None)
                if 1 <= x + y <= len(q):
                    cl(nx, ny, q[x + y - 1])
                if c is not None and x + y + 1 <= len(q):
                    cl(-c, nx, ny, q[x + y])
        regs[(lo, hi)] = (r, q, c)
        return regs[(lo, hi)]
    if len(vs) <= k:
        return [], regs
    r, q, _ = build(0, len(vs))
    a, b = divmod(k + 1, p)
    if b == 0:
        out.append((-q[a - 1],))
    else:
        if a + 1 <= len(q):
            out.append((-q[a],))
        out.append(tuple(([-q[a - 1]] if a else []) + [-r[b - 1]]))
    return out, regs


def brute(k, p, mmax=9):
    bad = 0
    for m in range(2, mmax + 1):
        vs = list(range(1, m + 1))
        cls, _ = mto(vs, k, p, V62.Fresh(m))
        for bits in product((False, True), repeat=m):
            units = [(v if b else -v,) for v, b in zip(vs, bits)]
            res, _ = V89.cdcl(list(cls) + units, Counter())
            bad += (res == 'SAT') != (sum(bits) <= k)
    return bad


def proof(vs, local, regs, k, p):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), c, top)))
    R = W89.tree_registers(list(vs), c, top)
    fails = []

    def walk(lo, hi):
        if hi - lo == 1:
            return
        mid = lo + (hi - lo) // 2
        walk(lo, mid)
        walk(mid, hi)
        r, q, cN = regs[(lo, hi)]
        bits = [x for side in ((lo, mid), (mid, hi)) for x in regs[side][0] + regs[side][1]] + ([cN] if cN else [])
        for v in range(1, len(R[(lo, hi)]) + 1):
            a, b = divmod(v, p)
            targets = []
            if a >= 1:
                targets.append([-R[(lo, hi)][v - 1], q[a - 1]])
            if b >= 1:
                targets.append([-R[(lo, hi)][v - 1], r[b - 1]] + ([q[a]] if a < len(q) else []))
            for t in targets:
                try:
                    em.tree(t, bits)
                except AssertionError:
                    fails.append(((lo, hi), v, len(t)))
                    raise
    walk(0, len(vs))
    em.tree([], [])
    return em.lines


def instance(k, n, p):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, regs = mto(vs, k, p, fresh)
        holes.append((vs, [list(c) for c in local], regs))
    raw = [tuple(q) for q in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    return raw, pigeons, holes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    configs = [(2, 2), (3, 2), (3, 3)]
    check = {f'k{k}_p{p}': brute(k, p) for k, p in configs}
    print(json.dumps(dict(brute_force_mismatches=check)), flush=True)
    rows = []
    for k, p in configs:
        for n in (8, 16, 32, 64, 128):
            raw, pigeons, holes = instance(k, n, p)
            vs0, local0, regs0 = holes[0]
            row = dict(k=k, p=p, n=n, m=k * n + 1, clauses=len(raw))
            t0 = time.process_time()
            try:
                pr = proof(vs0, local0, regs0, k, p)
                row['tree_lines'], row['tree_build_cpu'] = len(pr), round(time.process_time() - t0, 2)
                hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=pr)]
                hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
                V100.write(d, f'tree_{k}_{p}_{n}', raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
            except AssertionError as e:
                row['tree_fail'] = str(e)[:120]
            if n <= 32 or (k == 2 and n <= 64):
                pr = W78.proof(vs0, local0, k)
                row['w78_lines'] = len(pr)
                hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
                hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
                V100.write(d, f'w78_{k}_{p}_{n}', raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
            rows.append(row)
            print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        for arm in ('tree', 'w78'):
            v = ver.get(f'{arm}_{r["k"]}_{r["p"]}_{r["n"]}')
            if v:
                r[f'{arm}_verified'], r[f'{arm}_verify_cpu'], r[f'{arm}_reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(brute_force_mismatches=check, rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
