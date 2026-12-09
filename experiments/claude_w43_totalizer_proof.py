"""W43: explicit polynomial certificates for weak PHP under the totalizer encoding.

V62's totalizer at-most-k over hole literals x_0..x_{m-1}: a balanced binary
tree (split xs[:len//2], xs[len//2:]); a leaf's register list is [x]; an
inner node with children registers a (len p), b (len q) gets registers
R[0..min(p+q, k+1)-1] (R[l-1] = 'at least l of the node's leaves') and the
upward clauses (-a[i-1] v -b[j-1] v R[i+j-1]) for 1 <= i+j <= len(R)
(terms with i = 0 or j = 0 omitted); the root gets the unit (-R[k]).
The verifier's 'tree' counter (tree_at_least) builds the same tree over the
same literal order with registers T (same lengths) and the downward clauses
(-T[n-1] v A[i] v B[j]) for i + j + 1 = n (terms beyond a child's length
omitted), plus the unit (T_root[k]).
Lemma family, per inner node bottom-up (children first), per level
l = 1 .. len(R):
  Q(p) = (-T[l-1] v R[l-1] v RA[p-1])   p = 1 .. min(l, len(RA))
         ('under T >= l and R < l, the left child has >= p', RA = left
          child's totalizer registers)
  L(l) = (-T[l-1] v R[l-1])
then the empty clause (root: T[k] unit, L gives R[k], the encoder's unit
(-R[k]) conflicts). Each line is checked by the verifier (RUP).
Size: O(k) levels x O(k) Q-lines per node, O(m) nodes: O(k^2 m) =
O(k^3 n) lines; certificate O(k^2 n^2 + k^3 n) literals.

Run from the repository root: python3 -m experiments.claude_w43_totalizer_proof
Written by Opus (Claude Opus 5.5) for todo.md task W43.
"""
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100

OUT = Path('experiments/results/w43-totalizer-proof')


def totalizer_with_nodes(vs, k, fresh):
    """V62.enc_totalizer, recording each inner node's (left regs, right regs, own regs)."""
    out, nodes = [], []

    def build(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, b = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        r = [fresh() for _ in range(min(len(a) + len(b), k + 1))]
        for i in range(len(a) + 1):
            for j in range(len(b) + 1):
                if 1 <= i + j <= len(r):
                    out.append(tuple(([-a[i - 1]] if i else []) + ([-b[j - 1]] if j else []) + [r[i + j - 1]]))
        nodes.append((a, b, r))
        return r
    if len(vs) <= k:
        return [], []
    build(list(vs))
    out.append((-nodes[-1][2][k],))
    return out, nodes


def verifier_tree(vs, c, top):
    """The verifier's tree_at_least register layout (same traversal), node by node in the same order."""
    nxt = [top]
    nodes = []

    def build(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, b = build(xs[:len(xs) // 2]), build(xs[len(xs) // 2:])
        r = []
        for _ in range(min(len(a) + len(b), c)):
            nxt[0] += 1
            r.append(nxt[0])
        nodes.append((a, b, r))
        return r
    build(list(vs))
    return nodes


def lemma_proof(vs, local, tnodes, k):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    vnodes = verifier_tree(vs, k + 1, top)
    assert len(vnodes) == len(tnodes)
    lines = []
    for (ta, tb, tr), (va, vb, vr) in zip(tnodes, vnodes):
        assert len(tr) == len(vr)
        for l in range(1, len(tr) + 1):
            for p in range(1, min(l, len(ta)) + 1):
                lines.append([-vr[l - 1], tr[l - 1], ta[p - 1]])
            lines.append([-vr[l - 1], tr[l - 1]])
    lines.append([])
    return lines


def certificate(k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, nodes = totalizer_with_nodes(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], nodes))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V62.wphp(k, n, False, 'totalizer')]
    vs0, local0, nodes0 = holes[0]
    proof = lemma_proof(vs0, local0, nodes0, k)
    hs = [dict(lits=vs0, c=k, local=local0, counter='tree', proof=proof)]
    hs += [dict(lits=vs, c=k, local=local, counter='tree', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), len(proof)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w32 = {(r['encoding'], r['k'], r['n']): r for r in json.loads(Path('experiments/results/w32-certificate-growth/run.json').read_text())['rows']
           if r['presentation'] == 'original'}
    rows = []
    for k in (2, 3):
        for n in (8, 16, 32, 64):
            raw, cert, lines = certificate(k, n)
            name = f'totalizer_{k}_{n}'
            V100.write(d, name, raw, cert)
            rows.append(dict(k=k, n=n, m=k * n + 1, proof_lines=lines, cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                             w32_proof_lines=w32.get(('totalizer', k, n), {}).get('proof_lines'),
                             w32_cert_bytes=w32.get(('totalizer', k, n), {}).get('cert_bytes')))
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'totalizer_{r["k"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
