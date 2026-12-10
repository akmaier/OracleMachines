"""W66: weak PHP under binary and product at-most-one.

PHP(m = n + 1 pigeons, n holes); hole j's at-most-one over its m pigeon
literals is W21's binary (log) or product (2-D) encoding; bimander and
V62's Sinz for comparison.

Theorem. Let an at-most-one encoding E over x_0 .. x_{m-1} be
UP-exclusive: for every p, unit propagation on E plus the unit x_p sets
every other x_i false. Then the verifier's sequential counter at c = 1
(t[p][0], t[p][1]) is refuted by the 2m RUP lines, in order p = 0 .. m-1,
  A(p) = (-t[p][0] v x_0 v .. v x_p)     B(p) = (-t[p][1])
followed by the empty clause. A(0), B(0) are counter clauses. A(p): its
negation and (-t[p][0] v t[p-1][0] v x_p) give t[p-1][0], falsifying
A(p-1). B(p): with B(p-1), the counter clauses give x_p and t[p-1][0];
UP-exclusivity sets x_0 .. x_{p-1} false, falsifying A(p-1). The unit
t[m-1][1] of the counter and B(m-1) give the empty clause. So one hole
carries 2m + 1 lines and the others reference it: O(m) proof lines and
a certificate of size O(|F|).
Binary is UP-exclusive: x_p fixes every bit, and x_i (i != p) differs
from p in some bit j, so its clause (-x_i v +-b_j) becomes -x_i. Product:
x_p fixes its row and column; the pairwise row / column clauses falsify
the other rows and columns; x_i in another row or column loses its
(-x_i v row) or (-x_i v col) clause. Bimander: pairwise inside the group,
bits across groups. Sinz is UP-exclusive by its register chain.
UP-exclusivity is also checked mechanically per hole.

Measured: the capacity route (V81) and CDCL (V89) at 10 CPU s on
n = 8 .. 128 (originals); certificates built for every (encoding, n) and
checked by the standalone verifier.
Run from the repository root: python3 -m experiments.claude_w66_up_amo_php
Written by Opus (Claude Opus 5.5) for todo.md task W66.
"""
import json
from pathlib import Path

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w21_heldout_amo as W21
import experiments.claude_w46_commander_proof as W46

OUT = Path('experiments/results/w66-up-amo-php')
ENCODERS = dict(binary=W21.amo_binary, product=W21.amo_product, bimander=W21.amo_bimander,
                sinz=lambda vs, fresh: V62.enc_sinz(vs, 1, fresh))


def php(n, enc):
    m = n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        holes.append((vs, [list(c) for c in ENCODERS[enc](vs, fresh)]))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local in holes for c in local]
    return raw, pigeons, holes


def up_exclusive(vs, local):
    for p in vs:
        val = {p: True}
        changed = True
        while changed:
            changed = False
            for c in local:
                if any(val.get(abs(l)) == (l > 0) for l in c):
                    continue
                free = [l for l in c if abs(l) not in val]
                if not free:
                    return False                    # conflict from x_p alone: the encoding forbids x_p
                if len(free) == 1:
                    val[abs(free[0])] = free[0] > 0
                    changed = True
        if any(val.get(v) is not False for v in vs if v != p):
            return False
    return True


def proof(vs, local):
    top = max([abs(l) for c in local for l in c] + [abs(l) for l in vs])
    t, _ = W46.counter(vs, 2, top)
    lines = []
    for p in range(len(vs)):
        lines.append([-t[p][0]] + vs[:p + 1])
        lines.append([-t[p][1]])
    lines.append([])
    return lines


def certificate(n, enc):
    raw, pigeons, holes = php(n, enc)
    vs0, local0 = holes[0]
    hs = [dict(lits=vs0, c=1, local=local0, counter='sequential', proof=proof(vs0, local0))]
    hs += [dict(lits=vs, c=1, local=local, counter='sequential', ref=0) for vs, local in holes[1:]]
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs), holes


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
            row = dict(encoding=enc, n=n, m=n + 1, clauses=len(raw), proof_lines=len(cert['holes'][0]['proof']),
                       up_exclusive=all(up_exclusive(vs, local) for vs, local in holes),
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
