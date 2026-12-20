"""L20-13: are K20-24's 60 s cdcl refutations of complete_q5_11 (03201) and its renamed copy (03231) -- v11 checks 19.1 /
68.9 s -- checked faster as hinted certificates? FROZEN HERE BEFORE THE RUN.
Per source (W6 original bytes): Z20-15's cdcl_hinted (V89's search with hints from its conflict analysis) uncapped;
the hinted certificate written as oracle-cert-13h extended_lrat (no definitions) and checked by
verify_certificate_v13_hints.py in a separate process (user CPU, max RSS); also the same proof clauses as a plain rup
certificate checked by v11 for comparison on this host and load. Recorded: solve CPU, lines, both checks.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_13_q5_hinted W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-13.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-13-q5-hinted')


def timed(verifier, cert):
    pr = subprocess.run(['/usr/bin/time', '-l', sys.executable, verifier, str(cert)], capture_output=True, text=True)
    tl = next((x for x in pr.stderr.splitlines() if 'real' in x and 'user' in x), '').replace(',', '.').split()
    rss = next((int(x.split()[0]) for x in pr.stderr.splitlines() if 'maximum resident set size' in x), None)
    return dict(rc=pr.returncode, out=(pr.stdout.strip().splitlines() or [''])[-1][:120], user=tl and float(tl[2]), max_rss_mb=rss and round(rss / 2 ** 20))


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_z20_15_v89_hints as Z15
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for sid in ('03201', '03231'):
        raw = (Path(w6) / 'src' / f'{sid}.cnf').read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        t = time.process_time()
        st, hp = Z15.cdcl_hinted([list(c) for c in cnf], Counter())
        solve = round(time.process_time() - t, 2)
        row = dict(id=sid, result=st, solve_cpu=solve, lines=len(hp) if st == 'UNSAT' else None)
        if st == 'UNSAT':
            (work / f'h{sid}.cnf').write_bytes(raw)
            (work / f'h{sid}.cert.json').write_text(json.dumps(dict(format='oracle-cert-13h', kind='extended_lrat', cnf_sha256=h, defs=[], proof=hp)))
            row['v13h'] = timed('verifier/verify_certificate_v13_hints.py', work / f'h{sid}.cert.json')
            (work / f'r{sid}.cnf').write_bytes(raw)
            (work / f'r{sid}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c, _ in hp))
            (work / f'r{sid}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'r{sid}.rup')))
            row['v11'] = timed('verifier/verify_certificate_v11.py', work / f'r{sid}.cert.json')
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
