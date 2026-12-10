"""W87: W86's adder lemmas without solver calls.

W86 derived each top-down lemma T(N) by CDCL on N's gadget. Here the
derivation is explicit. Node N = add(A, B) (A the longer input) has, per
position i, a gate with inputs A_i, B_i (if i < |B|), carry_in c_i (if
i >= 1), output S_i and carry_out c_{i+1}; the last carry is N's top bit.
Facts: S_N[i] false for i >= 1 (comparator at the root, the parent's T
below). Going down from the top position (carry_out false there, as it
is N's top output bit):
  xor2 / and2 (two inputs u, v): S = u xor v false and carry = u and v
     false, so u = v = 0. RUP of (-u): with u, the and2 clause
     (-u v -v v carry) gives -v, then the xor2 clause (-u v v v S) gives
     S: conflict. (-v) symmetrically.
  xor3 / maj (u, v, w): S = u xor v xor w false and maj false: all three
     false. RUP of (-u): with u, the maj clauses (-u v -v v z),
     (-u v -w v z) give -v, -w; the xor3 clause then gives S: conflict.
  So (-A_i), (-B_i), (-c_i) are emitted per position i >= 1 (c_i false is
  the next lower position's carry_out); at i = 0, carry_out c_1 false and
  the and2 clause give (-A_0 v -B_0) as RUP.
  A position without a gate (S_i is A_i itself) needs no line.
U(a, N) and W66's finish are W86's. Lines per node: at most 3 per bit
plus 1, so O(m) for T over the tree (sum of node widths) and O(m log m)
for U.

Run from the repository root: python3 -m experiments.claude_w87_adder_explicit
Written by Opus (Claude Opus 5.5) for todo.md task W87.
"""
from itertools import product
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w66_up_amo_php as W66

OUT = Path('experiments/results/w87-adder-explicit')


def adder_tree(vs, fresh):
    """V72.enc_adder(vs, 1, fresh) with the gates recorded per node:
    node = dict(out=[bits], A=, B=, gates=[(A_i, B_i or None, carry_in or None, S_i, carry_out or None, kind)])."""
    out = []

    def xor3(a, b, c):
        z = fresh()
        for sa, sb, sc in product((1, -1), repeat=3):
            zval = ((sa > 0) + (sb > 0) + (sc > 0)) % 2
            out.append((-sa * a, -sb * b, -sc * c, z if zval else -z))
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
                s = xor2(A[i], carry)
                carry = and2(A[i], carry)
                kind = 'xor2'
            elif carry is None:
                s = xor2(A[i], b)
                carry = and2(A[i], b)
                kind = 'xor2'
            else:
                s = xor3(A[i], b, carry)
                carry = maj(A[i], b, carry)
                kind = 'xor3'
            S.append(s)
            gates.append((A[i], b, cin, s, carry, kind))
        if carry is not None:
            S.append(carry)
        return dict(out=S, A=NA, B=NB, gates=gates, A_bits=A, B_bits=B)

    def tree(xs):
        if len(xs) == 1:
            return dict(out=[xs[0]], leaf=xs[0])
        return add(tree(xs[:len(xs) // 2]), tree(xs[len(xs) // 2:]))
    root = tree(list(vs))
    S = root['out']
    for i in range(1, len(S)):
        out.append(tuple([-S[i]] + [S[j] for j in range(i + 1, len(S))]))
    return out, root


def proof(vs, local, root):
    lines = [[-s] for s in reversed(root['out'][1:])]

    def down(N):
        if 'leaf' in N:
            return
        for i in range(len(N['gates']) - 1, 0, -1):
            a, b, cin, s, cout, kind = N['gates'][i]
            if kind == 'wire':
                continue
            for u in (a, b, cin):
                if u is not None:
                    lines.append([-u])
        a, b, cin, s, cout, kind = N['gates'][0]
        if kind != 'wire':
            lines.append([-a, -b])
        down(N['A'])
        down(N['B'])
    down(root)

    def up(N):
        if 'leaf' in N:
            return [N['leaf']]
        leaves = up(N['A']) + up(N['B'])
        for x in leaves:
            lines.append([-x, N['out'][0]])
        return leaves
    up(root)
    return lines + W66.proof(vs, local)


def certificate(n):
    m = n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, root = adder_tree(vs, fresh)
        holes.append((vs, [list(c) for c in local], root))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in V72.wphp(1, n, False, 'adder')]
    vs0, local0, root0 = holes[0]
    hs = [dict(lits=vs0, c=1, local=local0, counter='sequential', proof=proof(vs0, local0, root0))]
    hs += [dict(lits=vs, c=1, local=local, counter='sequential', ref=0) for vs, local, _ in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    w86 = {r['n']: r for r in json.loads(Path('experiments/results/w86-adder-proof/run.json').read_text())['rows']}
    rows = []
    for n in (8, 16, 32, 64, 128, 256):
        raw, cert = certificate(n)
        name = f'adder_{n}'
        V100.write(d, name, raw, cert)
        rows.append(dict(n=n, m=n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                         w86_lines=w86.get(n, {}).get('proof_lines'), cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                         cert=name))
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
