"""X5: where a single reusable adder proof applies -- explicit bound for W112.

W112's proof for one hole of weak PHP(kn + 1, n) under the adder at-most-k
(m = kn + 1 summands, balanced tree, t = bit_length(k)) has three parts;
upper bounds, per part:
  U  zero units      (w_root - t) + sum over internal nodes N of
                     3 * #{non-wire gate positions i >= t of N}
                     <= (w_root - t) + 3 * sum_N max(0, w_N - 1 - t),
                     w_N = bit width of N's sum = bit_length(size_N) (W87's
                     construction: max child width + 1 when a carry exists)
  V  value lemmas    per internal node, targets (v, u), 1 <= v <= min(size_N,
                     k + 1), u < min(v, 2^min(t, w_N)): at most
                     T = (k + 1)(k + 2) / 2; each target is a resolution tree
                     over at most b = 2t branch bits, so at most 2^(b+1) - 1
                     lines: V <= (m - 1) * T * (2^(2t+1) - 1)
  F  final           at most 2^(t+1) - 1 lines
  so lines <= U + V + F = O(m * k^4) for a balanced tree (2^(2t) < 4(k+1)^2).
The certificate also has n - 1 `ref` holes and n * (#local clauses) input
clauses; both are counted. The traces are compared with the bound on W112's
15 (k, n), then on fresh k = 4, 5 (n = 8 .. 64), and on two skewed trees
(left child a quarter of the leaves; a left-deep chain), where the
encoding's nodes do not coincide with the verifier's balanced tree: there
the lemmas are attempted only at coinciding nodes (as W113) and the first
failing inference is kept.

Run from the repository root: python3 -m experiments.claude_x5_adder_bound
Written by Opus (Claude Opus 5.5) for todo.md task X5.
"""
from collections import Counter
from itertools import product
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

OUT = Path('experiments/results/x5-adder-bound')


def adder_tree(vs, k, fresh, split):
    """W87.adder_tree + W89's comparator, with the split rule as a parameter (split(len) -> size of the left part)."""
    out = []

    def xor3(a, b, c):
        z = fresh()
        for sa, sb, sc in product((1, -1), repeat=3):
            out.append((-sa * a, -sb * b, -sc * c, z if ((sa > 0) + (sb > 0) + (sc > 0)) % 2 else -z))
        return z

    def maj(a, b, c):
        z = fresh()
        out.extend([(-a, -b, z), (-a, -c, z), (-b, -c, z), (a, b, -z), (a, c, -z), (b, c, -z)])
        return z

    def xor2(a, b):
        z = fresh()
        out.extend([(-a, -b, -z), (a, b, -z), (a, -b, z), (-a, b, z)])
        return z

    def and2(a, b):
        z = fresh()
        out.extend([(-a, -b, z), (a, -z), (b, -z)])
        return z

    def add(NA, NB):
        A, B = NA['out'], NB['out']
        if len(A) < len(B):
            A, B = B, A
        S, carry, gates = [], None, []
        for i in range(len(A)):
            b = B[i] if i < len(B) else None
            cin = carry
            if b is None and carry is None:
                S.append(A[i])
                gates.append((A[i], None, None, A[i], None, 'wire'))
                continue
            if b is None:
                s, carry, kind = xor2(A[i], carry), and2(A[i], carry), 'xor2'
            elif carry is None:
                s, carry, kind = xor2(A[i], b), and2(A[i], b), 'xor2'
            else:
                s, carry, kind = xor3(A[i], b, carry), maj(A[i], b, carry), 'xor3'
            S.append(s)
            gates.append((A[i], b, cin, s, carry, kind))
        if carry is not None:
            S.append(carry)
        return dict(out=S, A=NA, B=NB, gates=gates)

    def tree(lo, hi):
        if hi - lo == 1:
            return dict(out=[vs[lo]], leaf=vs[lo], lo=lo, hi=hi)
        mid = lo + split(hi - lo)
        N = add(tree(lo, mid), tree(mid, hi))
        N['lo'], N['hi'] = lo, hi
        return N
    root = tree(0, len(vs))
    S = root['out']
    K = [(k >> i) & 1 for i in range(len(S))]
    if k < 1 << len(S):
        for i in range(len(S)):
            if K[i] == 0:
                out.append(tuple([-S[i]] + [-S[j] for j in range(i + 1, len(S)) if K[j]] +
                                 [S[j] for j in range(i + 1, len(S)) if not K[j]]))
    return out, root


SPLITS = {'balanced': lambda s: s // 2, 'quarter': lambda s: max(1, s // 4), 'chain': lambda s: s - 1}


def nodes(N):
    if 'leaf' in N:
        return []
    return [N] + nodes(N['A']) + nodes(N['B'])


def bound(root, k, m):
    t = k.bit_length()
    U = max(0, len(root['out']) - t) + sum(3 * sum(1 for i, g in enumerate(N['gates']) if i >= t and g[5] != 'wire')
                                           for N in nodes(root))
    T = (k + 1) * (k + 2) // 2
    V = (m - 1) * T * ((1 << (2 * t + 1)) - 1)
    return dict(U=U, V=V, F=(1 << (t + 1)) - 1, total=U + V + (1 << (t + 1)) - 1)


def proof(vs, local, root, k):
    """W112's proof, instrumented; lemmas only at encoding nodes whose leaf range is a verifier node."""
    c, t = k + 1, k.bit_length()
    top = max([abs(l) for cl in local for l in cl] + [abs(l) for l in vs])
    em = W92.Emitter(VC.normalize(local + VC.tree_at_least(list(vs), c, top)))
    R = W89.tree_registers(list(vs), c, top)
    st = Counter()
    per_target = []
    S = root['out']
    try:
        for i in range(len(S) - 1, t - 1, -1):
            em.tree([-S[i]], [])
        for N in nodes(root):                      # pre-order: parent before children (top-down)
            for i in range(len(N['gates']) - 1, t - 1, -1):
                a, b, cin, s, cout, kind = N['gates'][i]
                if kind != 'wire':
                    for x in (a, b, cin):
                        if x is not None:
                            em.tree([-x], [])
    except AssertionError as e:
        return em.lines, dict(st, units=len(em.lines), failed='zero unit', first_failure=str(e)[:120]), per_target
    st['units'] = len(em.lines)

    def walk(N):
        if 'leaf' in N:
            return None
        fa, fb = walk(N['A']), walk(N['B'])
        if fa or fb:
            return fa or fb
        st['encoding_nodes'] += 1
        if (N['lo'], N['hi']) not in R:
            st['not_coinciding'] += 1
            return None
        low = N['out'][:t]
        bits = list(N['A']['out'][:t]) + list(N['B']['out'][:t])
        r = R[(N['lo'], N['hi'])]
        for v in range(1, len(r) + 1):
            for u in range(min(v, 1 << len(low))):
                before = len(em.lines)
                try:
                    em.tree([-r[v - 1]] + [(-low[i] if (u >> i) & 1 else low[i]) for i in range(len(low))], bits)
                except AssertionError as e:
                    return f'node {N["lo"]}-{N["hi"]} v={v} u={u}: {str(e)[:100]}'
                per_target.append(len(em.lines) - before)
                st['targets'] += 1
        return None
    fail = walk(root)
    if fail:
        return em.lines, dict(st, failed='value lemma', first_failure=fail), per_target
    before = len(em.lines)
    try:
        em.tree([], list(S[:t]))
    except AssertionError as e:
        return em.lines, dict(st, failed='final', first_failure=str(e)[:120]), per_target
    st['final'] = len(em.lines) - before
    return em.lines, dict(st), per_target


def instance(n, k, split):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = adder_tree(vs, k, fresh, SPLITS[split])
        holes.append((vs, [list(c) for c in local], root))
    return [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local], pigeons, holes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w112 = {(r['k'], r['n']): r['proof_lines'] for r in json.loads(Path('experiments/results/w112-adder-linear/run.json').read_text())['rows']}
    cases = [('balanced', k, n) for k in (1, 2, 3) for n in (8, 16, 32, 64, 128)]
    cases += [('balanced', k, n) for k in (4, 5) for n in (8, 16, 32, 64)]
    cases += [(sp, k, n) for sp in ('quarter', 'chain') for k in (2, 3) for n in (8, 16)]
    rows = []
    for sp, k, n in cases:
        raw, pigeons, holes = instance(n, k, sp)
        vs0, local0, root0 = holes[0]
        t0 = time.process_time()
        lines, st, per = proof(vs0, local0, root0, k)
        b = bound(root0, k, k * n + 1)
        row = dict(split=sp, k=k, n=n, m=k * n + 1, t=k.bit_length(), clauses=len(raw), input_clauses_per_hole=len(local0),
                   refs=n - 1, lines=len(lines), **st, max_lines_per_target=max(per, default=0),
                   mean_lines_per_target=round(sum(per) / len(per), 2) if per else None,
                   bound=b, within_bound=len(lines) <= b['total'], units_within=st.get('units', 0) <= b['U'],
                   w112_lines=w112.get((k, n)) if sp == 'balanced' else None, build_cpu=round(time.process_time() - t0, 2))
        if 'failed' not in st:
            hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=lines)]
            hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
            row['cert'] = f'{sp}_{k}_{n}'
            V100.write(d, row['cert'], raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
        rows.append(row)
        print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        if 'cert' in r:
            v = ver[r['cert']]
            r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps({k: r.get(k) for k in ('split', 'k', 'n', 'lines', 'w112_lines', 'units', 'targets', 'max_lines_per_target',
                                                 'within_bound', 'failed', 'first_failure', 'verified', 'verify_cpu')}))


if __name__ == '__main__':
    main()
