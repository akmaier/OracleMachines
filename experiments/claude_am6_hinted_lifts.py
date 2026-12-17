"""AM6: AL7's hinted format (verifier/verify_certificate_v13_hints.py) on AK7's three j = 3 lifts (C9, K4, Petersen;
10.4 - 16.3 s with v13) and AL2's Q6 certificate (10.7 s) -- each hinted check under 1 s, verdicts equal?
Per certificate: AL7's hint generator (offline), v13 check_extended CPU and the hinted check CPU (in-process).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am6_hinted_lifts
Written by Opus (Claude Opus 5.5) for todo.md task AM6.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_hints as V13H   # noqa: E402

OUT = Path('experiments/results/am6-hinted-lifts')


def certs():
    import experiments.claude_ak7_general_lift as AK7
    import experiments.claude_al2_queens_symmetry as AL2
    for name in ('C9', 'K4', 'Petersen'):
        cnf, defs, proof, _ = AK7.certificate(name, 3)
        yield f'AK7 {name} j=3', cnf, defs, proof
    cnf, defs, proof, _ = AL2.certificate(6)
    yield 'AL2 Q6 / 6', cnf, defs, proof


def main():
    import experiments.claude_al7_hinted_v13 as AL7
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, cnf, defs, proof in certs():
        cl = [tuple(c) for c in cnf]
        t = time.process_time(); hp = AL7.hint(cl, defs, proof); gen = time.process_time() - t
        t = time.process_time(); a = V13.check_extended(cl, dict(defs=defs, proof=proof)); ta = time.process_time() - t
        t = time.process_time(); b = V13H.check_hinted(cl, dict(defs=defs, proof=hp)); tb = time.process_time() - t
        r = dict(certificate=name, lines=len(proof), hints=sum(len(h) for _, h in hp), hint_gen_cpu=round(gen, 2),
                 v13=[bool(a[0]), round(ta, 3)], hinted=[bool(b[0]), round(tb, 3)], equal=bool(a[0]) == bool(b[0]),
                 under_1s=tb < 1.0, speedup=round(ta / max(tb, 1e-6), 1))
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
