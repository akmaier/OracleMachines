"""W82: certificates for a non-UP-exclusive at-most-one (binary through XOR).

W68's boundary encoding: pigeon i, bit j with pair (y1_j, y2_j):
  bit 1: (-x_i v y1 v y2), (-x_i v -y1 v -y2)      (y1 xor y2 = 1)
  bit 0: (-x_i v y1 v -y2), (-x_i v -y1 v y2)      (y1 xor y2 = 0)
Not UP-exclusive (x_p alone fixes no variable), so W66's 2m-line proof is
rejected. Lemmas: for every pair a < b of hole positions, with j the
lowest bit where a and b differ,
  P1(a, b) = (-x_a v -x_b v y1_j)     RUP: with y1_j false, a's two clauses
             for bit j force y2_j one way and b's the other way
  P2(a, b) = (-x_a v -x_b)            RUP: with P1, y1_j is true, and again
             the two bit-j clause pairs force y2_j both ways
After these the hole contains all pairwise exclusions, so it is
UP-exclusive and W66's 2m + 1 lines finish the refutation.
Lines: 2 C(m, 2) + 2m + 1 = O(m^2) on one hole; the others reference it.
The source has m * ceil(log2 m) * 2 clauses per hole, so the certificate
is O(m^2) against an O(n m log m) formula -- polynomial, not linear.
Measured: certificates for n = 8 .. 128, standalone verifier; compared
with the capacity route's CPU from W68.

Run from the repository root: python3 -m experiments.claude_w82_xor_layer_proof
Written by Opus (Claude Opus 5.5) for todo.md task W82.
"""
import json
import math
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w66_up_amo_php as W66
import experiments.claude_w68_up_amo_heldout as W68

OUT = Path('experiments/results/w82-xor-layer-proof')


def binary_xor_pairs(vs, fresh):
    k = max(1, math.ceil(math.log2(len(vs))))
    pairs = [(fresh(), fresh()) for _ in range(k)]
    out = []
    for i, x in enumerate(vs):
        for j, (y1, y2) in enumerate(pairs):
            if (i >> j) & 1:
                out += [(-x, y1, y2), (-x, -y1, -y2)]
            else:
                out += [(-x, y1, -y2), (-x, -y1, y2)]
    return out, pairs


def proof(vs, local, pairs):
    lines = []
    for a in range(len(vs)):
        for b in range(a + 1, len(vs)):
            j = ((a ^ b) & -(a ^ b)).bit_length() - 1
            y1 = pairs[j][0]
            lines.append([-vs[a], -vs[b], y1])
            lines.append([-vs[a], -vs[b]])
    return lines + W66.proof(vs, local)


def certificate(n):
    m = n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        local, pairs = binary_xor_pairs(vs, fresh)
        holes.append((vs, [list(c) for c in local], pairs))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    assert raw == [tuple(c) for c in W68.certificate(n, 'binary_xor')[0]]
    vs0, local0, pairs0 = holes[0]
    hs = [dict(lits=vs0, c=1, local=local0, counter='sequential', proof=proof(vs0, local0, pairs0))]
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
        name = f'binary_xor_{n}'
        V100.write(d, name, raw, cert)
        m = n + 1
        r68 = w68.get(('binary_xor', n), {})
        rows.append(dict(n=n, m=m, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                         predicted=2 * (m * (m - 1) // 2) + 2 * m + 1, cert_bytes=(d / f'{name}.cert.json').stat().st_size,
                         route_decided=r68.get('capacity'), route_cpu=r68.get('capacity_cpu'), cert=name))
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
