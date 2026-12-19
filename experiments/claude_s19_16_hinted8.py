"""S19-16: verifier v17 (AT7's hinted split) on AR12's 8-position Golomb m = 10, L = 54 certificate (256 cases,
AR7WORK/golomb10_54_8.cert.json): AN6 hints per case, v17 check from file (CPU), compared with AR12's v15 / v3 CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_16_hinted8 AR7WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task S19-16.
"""
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/s19-16-hinted8')


def main(ar7, work):
    sys.path.insert(0, 'verifier')
    import verify_certificate as V1
    import experiments.claude_an6_fast_hints as AN6
    ar7, work = Path(ar7), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    cert = json.loads((ar7 / 'golomb10_54_8.cert.json').read_text())
    raw = (ar7 / 'golomb10_54_8.cnf').read_bytes()
    src = [tuple(c) for c in V1.read_dimacs(ar7 / 'golomb10_54_8.cnf')]
    t = time.process_time()
    hc = [dict(sigma=c['sigma'], proof=AN6.hint_fast(src + [(l,) for l in c['sigma']], [], c['proof_lines'])) for c in cert['cases']]
    gen = round(time.process_time() - t, 1)
    (work / 'g8.cnf').write_bytes(raw)
    (work / 'g8.cert.json').write_text(json.dumps(dict(format='oracle-cert-17', kind='split_hinted', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                       sep=cert['sep'], cases=hc)))
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v17.py', str(work / 'g8.cert.json')], capture_output=True, text=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    ar12 = json.loads(Path('experiments/results/ar7-split-v15/run.json').read_text())['split8']
    out = dict(cases=len(hc), lines=sum(len(c['proof']) for c in hc), hint_gen_cpu=gen,
               v17=dict(returncode=pr.returncode, output=pr.stdout.strip()[-80:], cpu=round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 1)),
               ar12=dict(v15_cpu=ar12['v15']['cpu'], v3_cpu=ar12['v3']['cpu'], solve_cpu=ar12['solve_cpu']))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
