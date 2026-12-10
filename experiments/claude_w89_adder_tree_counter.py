"""W89: adder at-most-k (k >= 2) certificates via the verifier's tree counter.

W88: with the sequential counter, k >= 2 needs leaf-set lemmas. The
verifier's "tree" counter (a totalizer over the hole literals, balanced
split in the given order) splits exactly like V72's adder tree
(tree(xs[:len//2]), tree(xs[len//2:])), so the two trees align node by node.
Totalizer node registers r_N[v] (v = 1 .. min(size, k + 1)) mean "at least
v of N's leaves" and only have upward clauses (-r_N[v] v a[i+1] v b[j+1]),
i + j + 1 = v.
Lemmas, bottom-up over internal nodes N, for v = 1 .. min(size, k + 1) and
every value u < v (u < 2^width(S_N)):
  L(N, v, u) = (-r_N[v] v "S_N != u")   (S_N's bits not equal to u's binary pattern)
derived by V89's CDCL on N's gadget: N's adder gate clauses, N's
totalizer clauses, the children's L lemmas (leaves need none: a leaf's
register and value are the literal itself) -- RUP lines extended by the
lemma's literals, emitted before it (as W46 / W86). The gadget's size is
bounded by a function of k and log m (N's gates and the clauses that
mention N's outputs, N's totalizer clauses, the children's lemmas). At the root: the counter's unit r_root[k + 1] and the lemmas
exclude every value <= k, the comparator excludes every value > k; a last
gadget CDCL over the root bits gives the empty clause.
Lines: per node O(f(k, log m)); O(m) nodes: polynomial.
Measured: k = 1 (control against W87), 2, 3; n = 8 .. 64; standalone verifier.

Run from the repository root: python3 -m experiments.claude_w89_adder_tree_counter
Written by Opus (Claude Opus 5.5) for todo.md task W89.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w87_adder_explicit as W87

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w89-adder-tree-counter')


def adder_tree_k(vs, k, fresh):
    """V72.enc_adder(vs, k, fresh) with W87's recorded tree (gates per node); comparator as V72."""
    out, root = W87.adder_tree(vs, fresh)
    S = root['out']
    n_cmp = len(S) - 1                        # W87 appended the k = 1 comparator: len(S) - 1 clauses
    body = out[:len(out) - n_cmp]
    K = [(k >> i) & 1 for i in range(len(S))]
    cmp_ = []
    if k < 1 << len(S):
        for i in range(len(S)):
            if K[i] == 0:
                cmp_.append(tuple([-S[i]] + [-S[j] for j in range(i + 1, len(S)) if K[j]] +
                                  [S[j] for j in range(i + 1, len(S)) if not K[j]]))
    return body + cmp_, root


def node_gate_clauses(N, local):
    vs = {abs(v) for g in N['gates'] for v in (g[3], g[4]) if v is not None and g[5] != 'wire'}
    return [c for c in local if any(abs(l) in vs for l in c)]


def tree_registers(lits, c, top):
    """Replicates the verifier's tree_at_least numbering; returns {id(node-range): registers} keyed by (lo, hi)."""
    nxt = [top]
    regs = {}

    def build(lo, hi):
        if hi - lo == 1:
            regs[(lo, hi)] = [lits[lo]]
            return regs[(lo, hi)]
        mid = lo + (hi - lo) // 2
        a, b = build(lo, mid), build(mid, hi)
        r = []
        for _ in range(min(len(a) + len(b), c)):
            nxt[0] += 1
            r.append(nxt[0])
        regs[(lo, hi)] = r
        return r
    build(0, len(lits))
    return regs


def gadget(clauses, lemma):
    st, proof = V89.cdcl([tuple(c) for c in clauses] + [(-l,) for l in lemma], Counter())
    assert st == 'UNSAT', lemma
    return [list(line) + list(lemma) for line in proof if line] + [list(lemma)]


def proof(vs, local, root, k):
    c = k + 1
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    tot = [list(x) for x in VC.tree_at_least(list(vs), c, top)]
    regs = tree_registers(list(vs), c, top)
    lines = []
    lemmas = {}

    def walk(N, lo, hi):
        if 'leaf' in N:
            return
        mid = lo + (hi - lo) // 2
        walk(N['A'], lo, mid)                   # W87 keeps A = first half, B = second half (as the totalizer)
        walk(N['B'], mid, hi)
        r = regs[(lo, hi)]
        rset = set(r)
        tclauses = [cl for cl in tot if abs(cl[0]) in rset and cl[0] < 0]
        child_lemmas = lemmas.get((lo, mid), []) + lemmas.get((mid, hi), [])
        base = node_gate_clauses(N, local) + tclauses + child_lemmas
        S = N['out']
        mine = []
        for v in range(1, len(r) + 1):
            for u in range(min(v, 1 << len(S))):
                lem = [-r[v - 1]] + [(-S[i] if (u >> i) & 1 else S[i]) for i in range(len(S))]
                lines.extend(gadget(base + mine, lem))
                mine.append(lem)
        lemmas[(lo, hi)] = mine
    walk(root, 0, len(vs))
    rr = regs[(0, len(vs))]
    final = [cl for cl in local if all(abs(l) in {abs(s) for s in root['out']} for l in cl)]   # comparator clauses
    if len(rr) >= c:
        lines.extend(gadget(final + lemmas[(0, len(vs))] + [[rr[c - 1]]], []))
    return lines


def certificate(n, k):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = adder_tree_k(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], root))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V72.wphp(k, n, False, 'adder')]
    vs0, local0, root0 = holes[0]
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=proof(vs0, local0, root0, k))]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for k in (1, 2, 3):
        for n in (8, 16, 32, 64):
            raw, cert = certificate(n, k)
            name = f'adder_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                             cert_bytes=(d / f'{name}.cert.json').stat().st_size, cert=name))
            print(json.dumps(rows[-1]), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[r['cert']]
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
