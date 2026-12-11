"""X42: perturbed and permuted renamings must be refused (negative control for X36).

X36 transports X31's order certificate to V88 renamings by recovering the
flip set against the regenerated original and confirming by exact bytes.
Inputs: V88 renamings of V72's order PHP(3, 16) (seed key 'x42'), then one
edit each (10 seeds per kind, seed 42042):
  perturb   one literal of one clause sign-flipped (a different instance)
  permute   the names of two variables swapped throughout (a renaming that
            is not a pure sign flip; the instance is isomorphic)
  shuffle   the clause order permuted (same instance)
For every edited input: X36.transport -> declined (with the stage) or a
certificate; a certificate is checked by the standalone verifier on the
edited bytes. For 'perturb', satisfiability is decided independently (V89,
60 s slice; a model is checked). Acceptance criterion: no certificate is
produced for any edited input (the confirmation step must catch every
mismatch); in particular none for a satisfiable perturbation.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x42_refusal_control
Written by Opus (Claude Opus 5.5) for todo.md task X42.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_x36_order_renamed as X36

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x42-refusal-control')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'tmp'
    d.mkdir(exist_ok=True)
    rng = random.Random(42042)
    base = V88.rename([tuple(c) for c in V72.wphp(3, 16, False, 'order')], 'x42')
    cert, info = X36.transport(base)
    rows = [dict(kind='none', result='certificate' if cert else 'declined', reason=None if cert else info)]
    vs = sorted({abs(l) for c in base for l in c})
    for kind in ('perturb', 'permute', 'shuffle'):
        for t in range(10):
            cnf = list(base)
            if kind == 'perturb':
                i = rng.randrange(len(cnf))
                c = list(cnf[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                cnf[i] = tuple(c)
                what = [i, j]
            elif kind == 'permute':
                a, b = rng.sample(vs, 2)
                sw = {a: b, b: a}
                cnf = [tuple((1 if l > 0 else -1) * sw.get(abs(l), abs(l)) for l in c) for c in cnf]
                what = [a, b]
            else:
                rng.shuffle(cnf)
                what = None
            row = dict(kind=kind, edit=what)
            cert, info = X36.transport(cnf)
            if cert is None:
                row.update(result='declined', reason=info)
            else:
                text = W6.dimacs([list(c) for c in cnf]).encode()
                (d / 'e.cnf').write_bytes(text)
                p = d / 'e.cert.json'
                p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(), **cert)))
                ok, why = VC.verify(p)
                row.update(result='certificate', verified=ok, reason=why)
            if kind == 'perturb':
                try:
                    r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 60.0)
                except (V93.Slice, TimeoutError):
                    r = None
                row['truth'] = r[0] if r else 'budget'
                if r and r[0] == 'SAT':
                    text = W6.dimacs([list(c) for c in cnf]).encode()
                    (d / 'm.cnf').write_bytes(text)
                    (d / 'm.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(text).hexdigest(),
                                                                    true=sorted(v for v, b in r[1].items() if b))))
                    row['model_ok'], _ = VM.verify(d / 'm.model.json')
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = dict(base=rows[0]['result'],
             by_kind={k: dict(Counter(f"{r['result']}: {(r.get('reason') or '')[:40]}" for r in rows if r['kind'] == k))
                      for k in ('perturb', 'permute', 'shuffle')},
             certificates_on_edited=sum(r['result'] == 'certificate' for r in rows[1:]),
             perturb_truth=dict(Counter(r.get('truth') for r in rows if r['kind'] == 'perturb')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
