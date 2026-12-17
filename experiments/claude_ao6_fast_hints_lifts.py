"""AO6: AN6's watch-literal hint generator on AK7's three j = 3 lifts, AL2's Q6 certificate and AN7's Q8 partition
certificate -- hint generation under 60 s and hinted checks under 1 s each? Verdicts compared with v13 (array checker for
AN7's 327k-line certificate, v13 check_rup for the others).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ao6_fast_hints_lifts
Written by Opus (Claude Opus 5.5) for todo.md task AO6.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_array as V13A   # noqa: E402
import verify_certificate_v13_hints as V13H   # noqa: E402

OUT = Path('experiments/results/ao6-fast-hints-lifts')


def certs():
    import experiments.claude_ak7_general_lift as AK7
    import experiments.claude_al2_queens_symmetry as AL2
    import experiments.claude_an7_queens_partition as AN7
    for name in ('C9', 'K4', 'Petersen'):
        cnf, defs, proof, _ = AK7.certificate(name, 3)
        yield f'AK7 {name} j=3', cnf, defs, proof, V13.check_extended
    cnf, defs, proof, _ = AL2.certificate(6)
    yield 'AL2 Q6 / 6', cnf, defs, proof, V13.check_extended
    cnf, defs, proof, _ = AN7.certificate()
    yield 'AN7 Q8 / 8', cnf, defs, proof, V13A.check_extended


def main():
    import experiments.claude_an6_fast_hints as AN6
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, cnf, defs, proof, ref in certs():
        cl = [tuple(c) for c in cnf]
        t = time.process_time(); hp = AN6.hint_fast(cl, defs, proof); gen = time.process_time() - t
        t = time.process_time(); b = V13H.check_hinted(cl, dict(defs=defs, proof=hp)); tb = time.process_time() - t
        t = time.process_time(); a = ref(cl, dict(defs=defs, proof=proof)); ta = time.process_time() - t
        r = dict(certificate=name, lines=len(proof), hints=sum(len(h) for _, h in hp), gen_cpu=round(gen, 2), gen_under_60s=gen < 60,
                 hinted=[bool(b[0]), b[1], round(tb, 3)], hinted_under_1s=tb < 1.0, reference=[bool(a[0]), round(ta, 2)], equal=bool(a[0]) == bool(b[0]))
        rows.append(r)
        print(json.dumps(r), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main()
