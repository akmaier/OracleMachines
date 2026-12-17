"""AK9: v13 with AG4's array RUP checker (verifier/verify_certificate_v13_array.py) vs v13 on AI8's certificates --
equal verdicts on M3 .. M7 and on AI8's M6 tampers, CPU per graph (in-process, process_time, best of 2; and CLI).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak9_array_v13 WORK
Written by Opus (Claude Opus 5.5) for todo.md task AK9.
"""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate_v13 as V13          # noqa: E402
import verify_certificate_v13_array as V13A   # noqa: E402

OUT = Path('experiments/results/ak9-array-v13')


def cli(v, path):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    p = subprocess.run([sys.executable, v, path], capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return p.stdout.strip(), round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)


def main(work):
    import experiments.claude_ai8_mycielski_lift as AI8
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(3, 8):
        cnf, defs, proof = AI8.certificate(i)
        cl, cert = [tuple(c) for c in cnf], dict(defs=defs, proof=proof)
        row = dict(graph=f'M{i}', lines=len(proof))
        for name, f in (('v13', V13.check_extended), ('v13_array', V13A.check_extended)):
            best = None
            for _ in range(2):
                t = time.process_time()
                ok, why = f(cl, cert)
                c = time.process_time() - t
                best = (ok, why, c) if best is None or c < best[2] else best
            row[name] = dict(ok=best[0], reason=best[1], cpu=round(best[2], 3))
        path = str(Path(work) / f'M{i}_k{i - 1}.cert.json')            # written by AI8's run
        if Path(path).exists():
            row['cli'] = {n: cli(v, path) for n, v in (('v13', 'verifier/verify_certificate_v13.py'), ('v13_array', 'verifier/verify_certificate_v13_array.py'))}
        row['equal'] = row['v13']['ok'] == row['v13_array']['ok']
        row['speedup'] = round(row['v13']['cpu'] / max(row['v13_array']['cpu'], 1e-6), 2)
        rows.append(row)
        print(json.dumps(row), flush=True)
    # AI8's tampers on M6 through both
    cnf, defs, proof = AI8.certificate(6)
    cl = [tuple(c) for c in cnf]
    T = {}
    d = json.loads(json.dumps(defs)); d[0][0] = 3; T['definition_not_fresh'] = (d, proof, cl)
    d = json.loads(json.dumps(defs)); d[0][2] = [d[1][0]]; T['definition_forward_literal'] = (d, proof, cl)
    T['lemma_dropped'] = (defs, proof[:5] + proof[6:], cl)
    d = json.loads(json.dumps(defs)); d[0][1] = 'or'; T['definition_op_flipped'] = (d, proof, cl)
    edge = next(j for j, c in enumerate(cl) if len(c) == 2 and (abs(c[0]) - 1) // 5 != (abs(c[1]) - 1) // 5)
    T['edge_clause_removed'] = (defs, proof, cl[:edge] + cl[edge + 1:])
    T['last_line_dropped'] = (defs, proof[:-1], cl)
    tam = {}
    for k, (d, p, c) in T.items():
        a, b = V13.check_extended(c, dict(defs=d, proof=p)), V13A.check_extended(c, dict(defs=d, proof=p))
        tam[k] = dict(v13=[bool(a[0]), a[1]], v13_array=[bool(b[0]), b[1]], equal=bool(a[0]) == bool(b[0]))
        print(k, tam[k], flush=True)
    s = dict(load=os.getloadavg(), rows=rows, tamper=tam, all_equal=all(r['equal'] for r in rows) and all(t['equal'] for t in tam.values()))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
