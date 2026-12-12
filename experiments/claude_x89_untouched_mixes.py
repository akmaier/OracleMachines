"""X89: canonical hole order on untouched encoding mixes (test on untouched inputs, after X81 / X87).

X81 / X87 were developed on X75's 11 bases (sinz/order, totalizer/commander,
bubble/adder alternating, one order hole among Sinz, W94's w76_mixed).
New bases, all from X58's mixed weak-PHP generator (W69's encodings; the
pairwise / product / bimander / binary / mto encodings are not available in
that generator, so the new mixes are pairings and alternations not used
before):
  sinz/bubble, commander/adder, order/totalizer (alternating),
  sinz/commander/adder (period 3), one adder hole among totalizers,
  each at k = 2, 3 and n = 16, 32 (20 bases).
Transforms: X75's transform with fresh seeds 81081 + i, i < 10.
Arms (both frozen): X87's order on every transform; X81's order on the n = 16
transforms (X81 costs 50-70 s per transform at n = 32, X81 / X87).
Each certificate from X66's construct is checked by verify_certificate_v4.py.

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_x89_untouched_mixes
Written by Opus (Claude Opus 5.5) for todo.md task X89.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_w6_cold_union as W6
import experiments.claude_x58_shape_refusal as X58
import experiments.claude_x75_class_invariance as X75
import experiments.claude_x81_polarity_canon as X81
import experiments.claude_x87_fast_canon as X87

sys.path.insert(0, 'verifier')
import verify_certificate_v4 as V4   # noqa: E402

OUT = Path('experiments/results/x89-untouched-mixes')
T = 10


def bases():
    out = []
    for k in (2, 3):
        for n in (16, 32):
            for pat in (('sinz', 'bubble'), ('commander', 'adder'), ('order', 'totalizer'), ('sinz', 'commander', 'adder')):
                out.append((f"{'/'.join(pat)} k={k} n={n}", k, n, X58.php(k, n, [pat[j % len(pat)] for j in range(n)])))
            out.append((f'one adder among totalizer k={k} n={n}', k, n, X58.php(k, n, ['adder' if j == 3 else 'totalizer' for j in range(n)])))
    return out


def check(d, t, cert):
    if cert is None:
        return 'declined', None
    text = W6.dimacs([list(c) for c in t]).encode()
    (d / 'r.cnf').write_bytes(text)
    p = d / 'r.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
    ok, why = V4.verify(p)
    return ('verified' if ok else 'rejected'), why


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rows = []
    with (OUT / 'run.jsonl').open('w') as f:
        for name, k, n, cnf in bases():
            _, info0 = X87.construct(cnf)
            for i in range(T):
                seed = 81081 + i
                t = X75.transform(cnf, seed)
                row = dict(base=name, k=k, n=n, seed=seed, base_classes=info0.get('classes'))
                arms = (('x87', X87.construct), ('x81', X81.construct)) if n == 16 else (('x87', X87.construct),)
                for arm, fn in arms:
                    t0 = time.process_time()
                    cert, info = fn(t)
                    cpu = round(time.process_time() - t0, 2)
                    res, why = check(d, t, cert)
                    row[arm] = dict(classes=info.get('classes'), lines=info.get('proof_lines'), build_cpu=cpu, result=res, reason=why,
                                    stage=info.get('stage'), leaves_max=info.get('leaves_max'), budget_hit=info.get('budget_hit'))
                rows.append(row)
                f.write(json.dumps(row) + '\n')
                f.flush()
            g = [r for r in rows if r['base'] == name]
            print(json.dumps(dict(base=name, base_classes=g[0]['base_classes'],
                                  **{a: dict(classes=dict(Counter(r[a]['classes'] for r in g)), results=dict(Counter(r[a]['result'] for r in g)),
                                             cpu=(min(r[a]['build_cpu'] for r in g), max(r[a]['build_cpu'] for r in g)),
                                             leaves=max(r[a]['leaves_max'] or 0 for r in g), budget_hit=sum(r[a]['budget_hit'] or 0 for r in g))
                                     for a in ('x87', 'x81') if a in g[0]})), flush=True)
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    s = {}
    for a in ('x87', 'x81'):
        g = [r for r in rows if a in r]
        s[a] = dict(n=len(g), by_result=dict(Counter(r[a]['result'] for r in g)), rejected=sum(r[a]['result'] == 'rejected' for r in g),
                    classes_equal_base=sum(r[a]['classes'] == r['base_classes'] for r in g),
                    split_bases=sorted({r['base'] for r in g if r[a]['classes'] != r['base_classes']}),
                    build_cpu_median=med([r[a]['build_cpu'] for r in g]), build_cpu_max=max(r[a]['build_cpu'] for r in g),
                    budget_hit_holes=sum(r[a]['budget_hit'] or 0 for r in g))
    s['x87_equal_x81'] = sum(r['x87']['classes'] == r['x81']['classes'] for r in rows if 'x81' in r)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
