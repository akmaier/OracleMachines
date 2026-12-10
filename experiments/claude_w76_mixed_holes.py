"""W76: weak PHP with a different at-most-one encoding per hole.

PHP(n + 1, n); hole j uses ENCS[j mod 7] (binary, product, Sinz, bimander
from W66; order, totalizer, commander at k = 1 from W68), so consecutive
holes never share an encoding and `ref` only works within a class. All
seven are UP-exclusive (W66 / W68), so W66's 2m + 1-line proof applies per
class: the first hole of each class carries it and the others reference it.
Measured on originals, clause-order shuffles and signed renamings
(V88.rename): the capacity route (V81) and CDCL (V89) at 10 CPU s;
certificates (originals) checked by the standalone verifier.

Run from the repository root: python3 -m experiments.claude_w76_mixed_holes
Written by Opus (Claude Opus 5.5) for todo.md task W76.
"""
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w66_up_amo_php as W66
import experiments.claude_w68_up_amo_heldout as W68

OUT = Path('experiments/results/w76-mixed-holes')
ENCS = [('binary', W66.ENCODERS['binary']), ('product', W66.ENCODERS['product']), ('sinz', W66.ENCODERS['sinz']),
        ('bimander', W66.ENCODERS['bimander']), ('order', W68.ENCODERS['order']),
        ('totalizer', W68.ENCODERS['totalizer']), ('commander', W68.ENCODERS['commander'])]


def instance(n):
    m = n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        name, enc = ENCS[j % len(ENCS)]
        holes.append((name, vs, [list(c) for c in enc(vs, fresh)]))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, _, local in holes for c in local]
    return raw, pigeons, holes


def certificate(n):
    raw, pigeons, holes = instance(n)
    first, hs = {}, []
    for name, vs, local in holes:
        if name not in first:
            first[name] = len(hs)
            hs.append(dict(lits=vs, c=1, local=local, counter='sequential', proof=W66.proof(vs, local)))
        else:
            hs.append(dict(lits=vs, c=1, local=local, counter='sequential', ref=first[name]))
    return raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for n in (8, 16, 32, 64, 128):
        raw, cert = certificate(n)
        name = f'mixed_{n}'
        V100.write(d, name, raw, cert)
        sh = list(raw)
        random.Random(76 + n).shuffle(sh)
        for p, cnf in (('original', raw), ('shuffled', sh), ('renamed', V88.rename(raw, f'w76:{n}'))):
            row = dict(n=n, m=n + 1, presentation=p, clauses=len(cnf),
                       proof_lines=sum(len(h.get('proof', [])) for h in cert['holes']),
                       proof_holes=sum('proof' in h for h in cert['holes']),
                       cert_bytes=(d / f'{name}.cert.json').stat().st_size, cert=name if p == 'original' else None)
            for tag, r in (('capacity', V81.route), ('cdcl', V89.route)):
                t = V89.safe_trial(cnf, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_wrong'] = t['answer'] is True
                if tag == 'capacity':
                    row['v74_holes'] = t['work'].get('v74_holes')
            rows.append(row)
            print(json.dumps(row), flush=True)
    ver = V100.verify(d)
    for r in rows:
        if r['cert']:
            v = ver[r['cert']]
            r['verified'], r['verify_cpu'], r['reason'] = v['verified'], v['cpu'], v['reason']
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
