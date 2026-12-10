"""W86: certificates for weak PHP under V72's adder at-most-one (k = 1).

V72's adder: a balanced binary tree; node N = add(A, B) of its children's
output bit-vectors with xor2 / and2 / xor3 / maj gates (full definitions);
leaves are the literals; at the root the comparator for k = 1 forces every
output bit S[i], i >= 1, false (S <= 1). Not UP-exclusive (W68).
Lemmas (one hole carries them; the others reference it):
  T(N)  top-down, for each internal node N = add(A, B), given that N's bits
        S_N[i], i >= 1, are false (comparator at the root, T(parent)
        below): the units (-A[i]), (-B[i]) for i >= 1 and the clause
        (-A[0] v -B[0]). Each is derived by V89's CDCL on N's gadget alone
        (N's gate clauses, the facts -S_N[i], i >= 1, and the lemma as
        assumptions), whose RUP lines -- extended by the negated
        assumptions -- are emitted before the lemma, as in W46. A gadget
        has O(width) = O(log m) clauses, so each derivation has a size
        bounded by a function of log m.
  U(a, N) = (-x_a v S_N[0])  bottom-up, for each leaf a and each ancestor N:
        RUP -- with -S_N[0], U(a, child) gives the child's bit 0; T(N)
        gives -sibling[0] and all higher bits false; the gates then force
        the carry false and S_N[0] = child[0] = true.
  With U and T present the hole is UP-exclusive (x_p true sets, at each
  ancestor of p, the sibling's bit 0 false, and every x_q in that sibling
  false via U(q, sibling)); W66's 2m + 1 lines finish.
Lines: O(m log m) for U plus sum_N (gadget proofs) for T: polynomial.
Measured: certificates for n = 8 .. 128, standalone verifier; against the
capacity route's CPU from W68.

Run from the repository root: python3 -m experiments.claude_w86_adder_proof
Written by Opus (Claude Opus 5.5) for todo.md task W86.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w66_up_amo_php as W66

OUT = Path('experiments/results/w86-adder-proof')


def adder_tree(vs, fresh):
    """V72.enc_adder(vs, 1, fresh), recording the tree: returns (clauses, root, nodes); a node is
    dict(out=[bits], A=child, B=child, clauses=[gate clauses]) or a leaf dict(out=[x], leaf=x)."""
    out = []

    def gate_xor3(a, b, c, cl):
        z = fresh()
        for sa, sb, sc in product((1, -1), repeat=3):
            zval = ((sa > 0) + (sb > 0) + (sc > 0)) % 2
            cl.append((-sa * a, -sb * b, -sc * c, z if zval else -z))
        return z

    def gate_maj(a, b, c, cl):
        z = fresh()
        cl.extend([(-a, -b, z), (-a, -c, z), (-b, -c, z), (a, b, -z), (a, c, -z), (b, c, -z)])
        return z

    def gate_xor2(a, b, cl):
        z = fresh()
        cl.extend([(-a, -b, -z), (a, b, -z), (a, -b, z), (-a, b, z)])
        return z

    def gate_and2(a, b, cl):
        z = fresh()
        cl.extend([(-a, -b, z), (a, -z), (b, -z)])
        return z

    def add(NA, NB):
        A, B = NA['out'], NB['out']
        if len(A) < len(B):
            A, B = B, A
        cl, S, carry = [], [], None
        for i in range(len(A)):
            b = B[i] if i < len(B) else None
            if b is None and carry is None:
                S.append(A[i])
            elif b is None:
                S.append(gate_xor2(A[i], carry, cl))
                carry = gate_and2(A[i], carry, cl)
            elif carry is None:
                S.append(gate_xor2(A[i], b, cl))
                carry = gate_and2(A[i], b, cl)
            else:
                S.append(gate_xor3(A[i], b, carry, cl))
                carry = gate_maj(A[i], b, carry, cl)
        if carry is not None:
            S.append(carry)
        out.extend(cl)
        return dict(out=S, A=NA, B=NB, clauses=cl)

    def tree(xs):
        if len(xs) == 1:
            return dict(out=[xs[0]], leaf=xs[0])
        return add(tree(xs[:len(xs) // 2]), tree(xs[len(xs) // 2:]))
    root = tree(list(vs))
    S = root['out']
    for i in range(len(S)):                     # k = 1: K = [1, 0, 0, ..]
        if i >= 1:
            out.append(tuple([-S[i]] + [S[j] for j in range(i + 1, len(S))]))
    return out, root


def gadget_lemma(clauses, facts, lemma):
    """RUP lines deriving `lemma` from clauses + facts (as units), by CDCL on the gadget with the negated lemma;
    each line is extended by the lemma's literals (so it is implied without the assumptions)."""
    st, proof = V89.cdcl([tuple(c) for c in clauses] + [(f,) for f in facts] + [(-l,) for l in lemma], Counter())
    assert st == 'UNSAT', lemma
    return [list(line) + list(lemma) for line in proof if line] + [list(lemma)]


def proof(vs, local, root):
    lines = []
    # comparator units: S_root[i] false for i >= 1 (RUP from the comparator chain, top bit first)
    S = root['out']
    for i in range(len(S) - 1, 0, -1):
        lines.append([-S[i]])

    def down(N):
        if 'leaf' in N:
            return
        A, B = N['A']['out'], N['B']['out']
        facts = [-s for s in N['out'][1:]]
        for bits in (A, B):
            for i in range(len(bits) - 1, 0, -1):
                lines.extend(gadget_lemma(N['clauses'], facts, [-bits[i]]))
        lines.extend(gadget_lemma(N['clauses'], facts + [-a for a in A[1:]] + [-b for b in B[1:]], [-A[0], -B[0]]))
        down(N['A'])
        down(N['B'])
    down(root)

    def up(N):
        if 'leaf' in N:
            return [N['leaf']]
        leaves = up(N['A']) + up(N['B'])
        for a in leaves:
            lines.append([-a, N['out'][0]])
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
    w68 = {(r['encoding'], r['n']): r for r in json.loads(Path('experiments/results/w68-up-amo-heldout/run.json').read_text())['rows']}
    rows = []
    for n in (8, 16, 32, 64, 128):
        raw, cert = certificate(n)
        name = f'adder_{n}'
        V100.write(d, name, raw, cert)
        r68 = w68.get(('adder', n), {})
        rows.append(dict(n=n, m=n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                         cert_bytes=(d / f'{name}.cert.json').stat().st_size, route_decided=r68.get('capacity'),
                         route_cpu=r68.get('capacity_cpu'), cert=name))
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
