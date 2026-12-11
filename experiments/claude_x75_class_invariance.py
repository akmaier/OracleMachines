"""X75: shape classes under variable permutation, sign renaming and clause shuffling (negative control, after X60 / X66 / X69).

Bases: X60's generated mixed-encoding weak PHP (sinz/order, totalizer/
commander, bubble/adder alternating; one order hole among Sinz) at k = 2,
n = 16 and 32, and W94's three w76_mixed sources (n = 16, 32, 64; bytes read
from the prepared panel). Per base, 10 seeded transforms (seed 75075 + i):
a random permutation of the variable indices, a random sign flip per
variable, and a random clause order (literal order within clauses kept).
X66's construct (classes + counter choice + trim) runs on the transformed
clauses; a certificate is checked by verify_certificate_v4.py on the
transformed bytes. Requirements: 0 rejected certificates; class counts equal
to the untransformed base; transformed truth is the base's (all UNSAT).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x75_class_invariance W94DIR
Written by Opus (Claude Opus 5.5) for todo.md task X75.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

import experiments.claude_w6_cold_union as W6
import experiments.claude_x58_shape_refusal as X58
import experiments.claude_x66_classes_tree_trim as X66

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x75-class-invariance')
T = 10


def transform(cnf, seed):
    rng = random.Random(seed)
    vs = sorted({abs(l) for c in cnf for l in c})
    perm = dict(zip(vs, rng.sample(vs, len(vs))))
    sign = {v: rng.choice((1, -1)) for v in vs}
    out = [tuple(sign[abs(l)] * perm[abs(l)] * (1 if l > 0 else -1) for l in c) for c in cnf]
    rng.shuffle(out)
    return out


def bases(w94dir):
    out = []
    for n in (16, 32):
        for a, b in (('sinz', 'order'), ('totalizer', 'commander'), ('bubble', 'adder')):
            out.append((f'{a}/{b} n={n}', X58.php(2, n, [a if j % 2 == 0 else b for j in range(n)])))
        out.append((f'one order among sinz n={n}', X58.php(2, n, ['order' if j == 5 else 'sinz' for j in range(n)])))
    src = {s['id']: s for s in json.loads((Path(w94dir) / 'sources.json').read_text())}
    for sid in ('00107', '00109', '00111'):
        out.append((src[sid]['aliases'][0]['name'], [tuple(c) for c in VM.read_dimacs((Path(w94dir) / 'src' / f'{sid}.cnf').read_bytes())]))
    return out


def main(w94dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    for name, cnf in bases(w94dir):
        _, info0 = X66.construct(cnf)
        for i in range(T):
            t = transform(cnf, 75075 + i)
            cert, info = X66.construct(t)
            row = dict(base=name, seed=75075 + i, base_classes=info0.get('classes'), classes=info.get('classes'),
                       stage=info.get('stage'), lines=info.get('proof_lines'))
            if cert is None:
                row['result'] = 'declined'
            else:
                text = W6.dimacs([list(c) for c in t]).encode()
                (d / 'r.cnf').write_bytes(text)
                p = d / 'r.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
                ok, why = V4.verify(p)
                row.update(result='verified' if ok else 'rejected', reason=why)
            rows.append(row)
        g = [r for r in rows if r['base'] == name]
        print(json.dumps(dict(base=name, results=dict(Counter(r['result'] for r in g)), classes={r['classes'] for r in g} == {g[0]['base_classes']},
                              base_classes=g[0]['base_classes'])), flush=True)
    s = dict(n=len(rows), by_result=dict(Counter(r['result'] for r in rows)), rejected=sum(r['result'] == 'rejected' for r in rows),
             class_count_changed=sum(r['classes'] != r['base_classes'] for r in rows),
             declined=[(r['base'], r['seed'], r['stage']) for r in rows if r['result'] == 'declined'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
