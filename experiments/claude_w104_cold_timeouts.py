"""W104: the cold timeouts left after W103's capacity-first route.

33 W31-open UNSAT sources still time out in W103 (W6 16, W24 17). Per
source, in-process:
  dry       V74's hole finding alone (W102's dry pass): CPU, components
  find      V74.find with V81's fast capacity in a 60 s slice: found?, CPU
  emit      (if found) W98's proof sharing, then the standalone verifier
            on the source's bytes: verified?, CPU, proof lines
The phase that would cross the cold protocol's 10 s (import ~0.1 s, the
find, the in-run V68 check, verification) is reported; sources whose
find fails in 60 s are 'search'.

Run from the repository root: python3 -m experiments.claude_w104_cold_timeouts W6WORKDIR W24WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task W104.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w98_unflip as W98
import experiments.claude_w102_v62_open as W102

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/w104-cold-timeouts')


def main(w6, w24):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows103 = [json.loads(l) for l in open('experiments/results/w103-capacity-first/run.jsonl')]
    todo = [r for r in rows103 if r['result'] == 'timeout']
    wd = dict(w6=w6, w24=w24)
    rows = []
    for r in todo:
        text = (Path(wd[r['panel']]) / 'src' / f'{r["id"]}.cnf').read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(text)]
        row = dict(panel=r['panel'], id=r['id'], group=r['group'], name=r['name'], clauses=len(cnf))
        row['dry_cpu'], row['components'] = W102.dry(cnf)
        t0 = time.process_time()
        try:
            cert = V93.run_slice(lambda: W98.find_on(cnf), 60.0)
        except V93.Slice:
            cert = None
        row['find_cpu'] = round(time.process_time() - t0, 2)
        row['found'] = cert is not None
        if cert:
            p = d / f'{r["id"]}.cert.json'
            (d / f'{r["id"]}.cnf').write_bytes(text)
            p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(),
                                         kind='capacity_hall', **cert)))
            t0 = time.process_time()
            ok, why = VC.verify(p)
            row.update(verified=ok, reason=why, verify_cpu=round(time.process_time() - t0, 2),
                       proof_lines=sum(len(h.get('proof', [])) for h in cert['holes']),
                       proof_holes=sum('proof' in h for h in cert['holes']), holes=len(cert['holes']))
            row['phase'] = 'find' if row['find_cpu'] > 9 else ('verify' if row['find_cpu'] + row['verify_cpu'] > 9.5 else 'margin')
        else:
            row['phase'] = 'search'
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), phase=dict(Counter(r['phase'] for r in rows)),
             found_60s=sum(r['found'] for r in rows), verified=sum(bool(r.get('verified')) for r in rows),
             by_group={g: dict(Counter(r['phase'] for r in rows if r['group'] == g)) for g in dict.fromkeys(r['group'] for r in rows)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
