"""W20-02: does V20-12's NAE-block parity route fire on any W6 source besides 03121 / 03141?
Every W6 source (SCRATCH/w6/src, original bytes) through V20-12's route() (clauses only, no labels; its own decline
reasons); every certificate written as oracle-cert-22 and checked by verifier/verify_certificate_v22.py (separate
process). Truth from W6's sources.json, read only after the scan for the 0-wrong check. Decline reasons counted.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_w20_02_nae_scan W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task W20-02.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/w20-02-nae-scan')


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v20_12_nae_parity as V12
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    reasons, fired = Counter(), []
    t0 = time.process_time()
    paths = sorted((Path(w6) / 'src').glob('*.cnf'))
    for p in paths:
        raw = p.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        try:
            cert, info = V12.route(cnf)
        except Exception as e:
            cert, info = None, f'error {type(e).__name__}'
        if cert is None:
            reasons[info if isinstance(info, str) and not info.startswith('block with') and not info.startswith('variable incidences') else info.split(' ')[0] + ' ' + info.split(' ')[1]] += 1
            continue
        (work / f'{p.stem}.cnf').write_bytes(raw)
        (work / f'{p.stem}.cert.json').write_text(json.dumps(dict(format='oracle-cert-22', kind='rup_xor', cnf_sha256=hashlib.sha256(raw).hexdigest(), **cert)))
        r = subprocess.run([sys.executable, 'verifier/verify_certificate_v22.py', str(work / f'{p.stem}.cert.json')], capture_output=True, text=True)
        fired.append(dict(id=p.stem, v22_rc=r.returncode, v22=r.stdout.strip()[-100:], **info))
    truth = {r['id']: r['truth'] for r in json.loads((Path(w6) / 'sources.json').read_text())}
    for f in fired:
        f['truth'] = truth.get(f['id'])
        f['name'] = next((a['name'] for r in json.loads((Path(w6) / 'sources.json').read_text()) if r['id'] == f['id'] for a in r['aliases']), None)
    res = dict(sources=len(paths), fired=len(fired), certified=sum(f['v22_rc'] == 0 for f in fired),
               wrong=[f['id'] for f in fired if f['v22_rc'] == 0 and f['truth'] is not False], decline_reasons=dict(reasons.most_common()),
               cpu=round(time.process_time() - t0, 1), rows=fired)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
    for f in fired:
        print(json.dumps(f))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
