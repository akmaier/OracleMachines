"""W68: held-out test and boundary of W66's UP-exclusive theorem.

W66: if an at-most-one encoding is UP-exclusive (unit propagation from any
x_p sets all other x_i false), weak PHP(n + 1, n) has a certificate with
2m + 1 RUP lines on one hole and references on the others.
Held-out encodings (none used in W66): V72's order (ladder), V62's
totalizer, V72's commander and bubble at k = 1; bimander with groups of 3
and 4; a two-level product (rows and columns themselves product-encoded).
Boundary encodings (correct at-most-one, expected NOT UP-exclusive):
V72's adder at k = 1; binary through an XOR layer, where each bit b_j is
replaced by the parity of two fresh variables (y1 xor y2 = bit, two
3-literal clauses per pigeon and bit), so x_p fixes no single variable.
Per encoding and n = 8 .. 128: mechanical UP-exclusivity, W66's
certificate checked by the standalone verifier, the capacity route (V81)
and CDCL (V89) at 10 CPU s.

Run from the repository root: python3 -m experiments.claude_w68_up_amo_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W68.
"""
from itertools import combinations
import json
import math
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w66_up_amo_php as W66

OUT = Path('experiments/results/w68-up-amo-heldout')


def bimander(g):
    def enc(vs, fresh):
        groups = [vs[i:i + g] for i in range(0, len(vs), g)]
        out = [(-a, -b) for G in groups for a, b in combinations(G, 2)]
        k = max(1, math.ceil(math.log2(len(groups)))) if len(groups) > 1 else 0
        bits = [fresh() for _ in range(k)]
        for gi, G in enumerate(groups):
            for x in G:
                out += [(-x, b if (gi >> j) & 1 else -b) for j, b in enumerate(bits)]
        return out
    return enc


def product2(vs, fresh):
    w = max(1, math.ceil(math.sqrt(len(vs))))
    h = math.ceil(len(vs) / w)
    rows = [fresh() for _ in range(h)]
    cols = [fresh() for _ in range(w)]
    out = []
    for i, x in enumerate(vs):
        out += [(-x, rows[i // w]), (-x, cols[i % w])]
    for line in (rows, cols):
        out += W66.W21.amo_product(line, fresh) if len(line) > 3 else [(-a, -b) for a, b in combinations(line, 2)]
    return out


def binary_xor(vs, fresh):
    k = max(1, math.ceil(math.log2(len(vs))))
    pairs = [(fresh(), fresh()) for _ in range(k)]
    out = []
    for i, x in enumerate(vs):
        for j, (y1, y2) in enumerate(pairs):
            if (i >> j) & 1:                      # y1 xor y2 = 1
                out += [(-x, y1, y2), (-x, -y1, -y2)]
            else:                                 # y1 xor y2 = 0
                out += [(-x, y1, -y2), (-x, -y1, y2)]
    return out


ENCODERS = dict(
    order=lambda vs, fresh: V72.enc_order(vs, 1, fresh),
    totalizer=lambda vs, fresh: V62.enc_totalizer(vs, 1, fresh),
    commander=lambda vs, fresh: V72.enc_commander(vs, 1, fresh),
    bubble=lambda vs, fresh: V72.enc_bubble(vs, 1, fresh),
    bimander3=bimander(3), bimander4=bimander(4), product2=product2,
    adder=lambda vs, fresh: V72.enc_adder(vs, 1, fresh),
    binary_xor=binary_xor)
BOUNDARY = ('adder', 'binary_xor')


def certificate(n, enc):
    saved = dict(W66.ENCODERS)
    W66.ENCODERS[enc] = ENCODERS[enc]
    try:
        return W66.certificate(n, enc)
    finally:
        W66.ENCODERS.clear()
        W66.ENCODERS.update(saved)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in ENCODERS:
        for n in (8, 16, 32, 64, 128):
            raw, cert, holes = certificate(n, enc)
            name = f'{enc}_{n}'
            V100.write(d, name, raw, cert)
            row = dict(encoding=enc, boundary=enc in BOUNDARY, n=n, m=n + 1, clauses=len(raw),
                       proof_lines=len(cert['holes'][0]['proof']),
                       up_exclusive=all(W66.up_exclusive(vs, local) for vs, local in holes),
                       cert_bytes=(d / f'{name}.cert.json').stat().st_size)
            for tag, r in (('capacity', V81.route), ('cdcl', V89.route)):
                t = V89.safe_trial(raw, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_wrong'] = t['answer'] is True
            rows.append(row)
            print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        v = ver[f'{r["encoding"]}_{r["n"]}']
        r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
