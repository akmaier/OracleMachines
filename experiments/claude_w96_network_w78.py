"""W96: certificates for tree-less encodings (sorting / selection networks).

W90 left W72's networks without an aligned verifier counter. They are
UP-k-exclusive (W72), so W78's generic proof (top lines E(p, T), |T| = k-1,
T within x_0 .. x_{p-2}, plus a tail; no counter lemmas) applies without
any structure. Built here for both networks, k = 2 (n = 8 .. 32) and
k = 3 (n = 8 .. 16); standalone verification; lines against W69's formula
(the proof W72 uses).

Run from the repository root: python3 -m experiments.claude_w96_network_w78
Written by Opus (Claude Opus 5.5) for todo.md task W96.
"""
import json
from pathlib import Path

import experiments.claude_v100_emit_parity as V100
import experiments.claude_w69_up_k_exclusive as W69
import experiments.claude_w72_network_amk as W72
import experiments.claude_w78_short_up_k as W78

OUT = Path('experiments/results/w96-network-w78')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in W72.ENC:
        for k, ns in ((2, (8, 16, 32)), (3, (8, 12, 16))):
            for n in ns:
                raw, pigeons, holes = W72.php(k, n, enc)
                vs0, local0 = holes[0]
                pr = W78.proof(vs0, local0, k)
                hs = [dict(lits=vs0, c=k, local=local0, counter='sequential', proof=pr)]
                hs += [dict(lits=vs, c=k, local=local, counter='sequential', ref=0) for vs, local in holes[1:]]
                name = f'{enc}_{k}_{n}'
                V100.write(d, name, raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
                m = k * n + 1
                rows.append(dict(encoding=enc, k=k, n=n, m=m, proof_lines=len(pr), predicted=W78.predicted(k, m),
                                 w69_lines=W69.predicted(k, m), cert=name))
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
