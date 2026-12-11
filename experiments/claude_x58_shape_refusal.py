"""X58: X48's shape construct must refuse mixed and perturbed holes (negative control).

Inputs (k = 2, n = 16 unless stated; generators of W69.ENC):
  (a) mixed     weak PHP whose holes alternate two encodings: sinz/order,
                totalizer/commander, bubble/adder; and one hole of another
                encoding among 15 Sinz holes
  (b) perturbed order weak PHP with one clause of one hole edited, 12
                seeded edits each: literal flipped, clause dropped, clause
                duplicated
  (c) capacity  hole 0 encoded at most k + 1 (the instance is then SAT)
  (d) SAT       siblings m = k * n for the six families (V62 / V72 wphp sat)
Every input is passed to X48.construct; a certificate (if any) is checked by
verifier/verify_certificate_v4.py, and the truth is decided independently by
V89 CDCL (60 s slice). Requirement: no verified certificate on a SAT input;
declines reported by stage.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x58_shape_refusal
Written by Opus (Claude Opus 5.5) for todo.md task X58.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_w69_up_k_exclusive as W69
import experiments.claude_x48_shape_construct as X48

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x58-shape-refusal')


def php(k, n, encs, caps=None):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        raw += [tuple(c) for c in W69.ENC[encs[j]](vs, (caps or {}).get(j, k), fresh)]
    return raw


def inputs():
    k, n = 2, 16
    out = []
    for a, b in (('sinz', 'order'), ('totalizer', 'commander'), ('bubble', 'adder')):
        out.append(('mixed', f'{a}/{b} alternating', php(k, n, [a if j % 2 == 0 else b for j in range(n)])))
    out.append(('mixed', 'one order hole among sinz', php(k, n, ['order' if j == 5 else 'sinz' for j in range(n)])))
    base = php(k, n, ['order'] * n)
    m = k * n + 1
    rng = random.Random(58058)
    for kind in ('flip', 'drop', 'dup'):
        for t in range(12):
            cnf = list(base)
            i = rng.randrange(m, len(cnf))
            if kind == 'flip':
                c = list(cnf[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                cnf[i] = tuple(c)
            elif kind == 'drop':
                del cnf[i]
            else:
                cnf.insert(i, cnf[i])
            out.append(('perturbed', f'{kind}{t}', cnf))
    out.append(('capacity', 'hole 0 at most k + 1', php(k, n, ['order'] * n, {0: k + 1})))
    for fam, gen in (('sinz', V62), ('totalizer', V62), ('order', V72), ('adder', V72), ('bubble', V72), ('commander', V72)):
        out.append(('sat_sibling', fam, [tuple(c) for c in gen.wphp(k, n, True, fam)]))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    for cls, name, cnf in inputs():
        cert, info = X48.construct(cnf)
        row = dict(cls=cls, name=name, clauses=len(cnf), stage=info.get('stage'))
        if cert is not None:
            text = W6.dimacs([list(c) for c in cnf]).encode()
            (d / 'r.cnf').write_bytes(text)
            p = d / 'r.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
            ok, why = V4.verify(p)
            row.update(certificate=True, verified=ok, reason=why)
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 60.0)
            row['truth'] = r[0] if r else 'unknown'
        except (V93.Slice, TimeoutError):
            row['truth'] = 'unknown'
        row['unsound'] = bool(row.get('verified')) and row['truth'] == 'SAT'
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), unsound=sum(r['unsound'] for r in rows),
             by_class={c: dict(Counter(('verified' if r.get('verified') else 'rejected' if r.get('certificate') else f'declined:{r["stage"]}')
                                       + f'/{r["truth"]}' for r in rows if r['cls'] == c)) for c in ('mixed', 'perturbed', 'capacity', 'sat_sibling')})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
