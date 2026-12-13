"""X132: X5's skewed adder trees against the verifier's sequential counter (growing-family bound, after X5 / X117).

X5: quarter- and chain-split adder trees pass the zero units but fail at the value lemmas against the balanced tree
counter, because their nodes' leaf ranges do not coincide with the counter's nodes. X117: trimmed chains certify
near-linearly with the sequential counter. Here X5's trees (unchanged generator, full-width sums: no trimming, so no
bound lemmas are needed) are certified against the SEQUENTIAL counter, whose registers T(i, v) = "at least v + 1 among
x_0 .. x_i" are prefix sums:
  step 1   X5's zero units (top-down, unchanged)
  step 2   at every encoding node whose leaf range is a prefix [0, hi) and whose left child is a prefix [0, mid) (or a
           leaf at 0): value lemmas (-T(hi - 1, v - 1) or low_N != u) for u < v <= k + 1, emitted as trees over the
           low bits of both children (W92's Emitter, RUP-checked while emitted)
  step 3   the empty clause on the root's low bits
Prediction, written before running: chain-split trees (every node a prefix) certify; quarter-split trees fail at the
first prefix node whose right child is not a leaf, since the sequential counter steps one leaf at a time and a
multi-leaf right subtree's output fixes only its sum, not its leaves.
Inputs: k = 2, 3; n = 8, 16, 32 (and 64 for chain); certificates (oracle-cert-4, sequential counter, hole 0's proof,
other holes as refs) checked by verify_certificate_v4.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x132_skewed_sequential
Written by Opus (Claude Opus 5.5) for todo.md task X132.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_w92_adder_up_tree as W92
import experiments.claude_x5_adder_bound as X5

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x132-skewed-sequential')


def proof(vs, local, root, k):
    c, t = k + 1, k.bit_length()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.at_least(list(vs), c, top)))
    T = lambda i, j: top + i * c + j + 1
    S = root['out']
    st = dict(units=0, prefix_nodes=0, lemmas=0)
    try:
        for i in range(len(S) - 1, t - 1, -1):
            em.tree([-S[i]], [])
        for N in X5.nodes(root):
            for i in range(len(N['gates']) - 1, t - 1, -1):
                a, b, cin, s, cout, kind = N['gates'][i]
                if kind != 'wire':
                    for x in (a, b, cin):
                        if x is not None:
                            em.tree([-x], [])
    except AssertionError as e:
        return None, dict(st, failed='zero units', reason=str(e)[:100], lines=len(em.lines))
    st['units'] = len(em.lines)

    def low(N):
        return list(N['out'][:t])

    def walk(N):                                          # post-order over prefix nodes only
        if 'leaf' in N or N['lo'] != 0:
            return None
        A, B = N['A'], N['B']
        if not ('leaf' in A or A['lo'] == 0):
            return f'node 0-{N["hi"]}: left child not a prefix'
        f = walk(A)
        if f:
            return f
        st['prefix_nodes'] += 1
        hi, lN = N['hi'], low(N)
        bits = low(A) + low(B)
        for v in range(1, c + 1):
            for u in range(min(v, 1 << len(lN))):
                try:
                    em.tree([-T(hi - 1, v - 1)] + [(-lN[b] if (u >> b) & 1 else lN[b]) for b in range(len(lN))], bits)
                except AssertionError as e:
                    return f'node 0-{hi} (right child {"leaf" if "leaf" in B else str(B["hi"] - B["lo"]) + " leaves"}) v={v} u={u}: {str(e)[:60]}'
                st['lemmas'] += 1
        return None
    fail = walk(root)
    if fail:
        return None, dict(st, failed='value lemmas', reason=fail, lines=len(em.lines))
    try:
        em.tree([], low(root))
    except AssertionError as e:
        return None, dict(st, failed='final', reason=str(e)[:100], lines=len(em.lines))
    return em.lines, dict(st, lines=len(em.lines))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    cases = [(sp, k, n) for sp in ('chain', 'quarter') for k in (2, 3) for n in (8, 16, 32)] + [('chain', k, 64) for k in (2, 3)]
    for sp, k, n in cases:
        raw, pigeons, holes = X5.instance(n, k, sp)
        vs0, local0, root0 = holes[0]
        t0 = time.process_time()
        pr, info = proof(vs0, local0, root0, k)
        row = dict(split=sp, k=k, n=n, m=k * n + 1, hole_clauses=len(local0), build_cpu=round(time.process_time() - t0, 3), **info)
        if pr is not None:
            text = W6.dimacs([list(c) for c in raw]).encode()
            hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
            hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
            (d / 'r.cnf').write_bytes(text)
            p = d / 'r.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), kind='capacity_hall', pigeons=pigeons, holes=hs)))
            t1 = time.process_time()
            ok, why = V4.verify(p)
            row.update(verified=ok, verify_reason=why, verify_cpu=round(time.process_time() - t1, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
