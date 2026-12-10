"""W112: linear solver-free adder certificates for k = 1..3 (measured alternative to W92).

W92's node lemmas L(N, v, u) = (-R_N[v] v S_N != u) are a constant number
per node, but each is closed by branching over all bits of both children,
so lines grow with the node's bit width (about m log m in total). Here:
  1. Zero units. The comparator bounds the root sum by k, so every node's
     sum is <= k and its bits at positions >= t (t = bit_length(k)) are
     zero. Emitted as unit lines top-down: the root's high bits from the
     comparator chain, then in every node, from the top position down to
     t, the gate inputs (-a_i), (-b_i), (-cin_i) -- each RUP from the
     gate's sum and carry-out being zero (W87's step for k = 1, extended).
     Lines: O(sum of node widths) = O(m).
  2. Value lemmas on the low bits only: L'(N, v, u) = (-R_N[v] v
     S_N[:t] != u) for u < v <= k + 1, emitted by W92's emitter branching
     on the children's low t bits only (a constant number).
  3. The empty clause, branching on the root's low t bits.
Every line is checked by the verifier's RUP engine while emitting (W92's
Emitter); no solver call. Compared with W92 (UP-guided, all bits), W89
(gadget CDCL) and, at k = 1, W87; n = 8 .. 128; standalone verifier.

Run from the repository root: python3 -m experiments.claude_w112_adder_linear
Written by Opus (Claude Opus 5.5) for todo.md task W112.
"""
import json
from pathlib import Path
import sys
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w92_adder_up_tree as W92

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w112-adder-linear')


def proof(vs, local, root, k):
    c = k + 1
    t = k.bit_length()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), c, top)))
    R = W89.tree_registers(list(vs), c, top)
    unit = lambda x: em.tree([-x], [])
    S = root['out']
    for i in range(len(S) - 1, t - 1, -1):
        unit(S[i])

    def zeros(N):
        if 'leaf' in N:
            return
        for i in range(len(N['gates']) - 1, t - 1, -1):
            a, b, cin, s, cout, kind = N['gates'][i]
            if kind == 'wire':
                continue
            for x in (a, b, cin):
                if x is not None:
                    unit(x)
        zeros(N['A'])
        zeros(N['B'])
    zeros(root)
    n_units = len(em.lines)

    def walk(N, lo, hi):
        if 'leaf' in N:
            return
        mid = lo + (hi - lo) // 2
        walk(N['A'], lo, mid)
        walk(N['B'], mid, hi)
        low = N['out'][:t]
        bits = list(N['A']['out'][:t]) + list(N['B']['out'][:t])
        r = R[(lo, hi)]
        for v in range(1, len(r) + 1):
            for u in range(min(v, 1 << len(low))):
                em.tree([-r[v - 1]] + [(-low[i] if (u >> i) & 1 else low[i]) for i in range(len(low))], bits)
    walk(root, 0, len(vs))
    em.tree([], list(S[:t]))
    return em.lines, n_units


def certificate(n, k):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = W89.adder_tree_k(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], root))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    vs0, local0, root0 = holes[0]
    t0 = time.process_time()
    pr, n_units = proof(vs0, local0, root0, k)
    build = time.process_time() - t0
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=pr)]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), build, n_units


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w92 = {(r['k'], r['n']): r for r in json.loads(Path('experiments/results/w92-adder-up-tree/run.json').read_text())['rows']}
    rows = []
    for k in (1, 2, 3):
        for n in (8, 16, 32, 64, 128):
            raw, cert, build, n_units = certificate(n, k)
            name = f'adder_{k}_{n}'
            V100.write(d, name, raw, cert)
            p = w92.get((k, n), {})
            rows.append(dict(k=k, n=n, m=k * n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                             zero_units=n_units, build_cpu=round(build, 2), w92_lines=p.get('proof_lines'),
                             w92_verify_cpu=p.get('verify_cpu'), w89_lines=p.get('w89_lines'), cert=name))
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
