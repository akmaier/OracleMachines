"""S19-14: AG1's z3-UNSAT random sources 02188 and 02189 (random_250_1 / _2): V89 on the original bytes (regenerated W6,
sha256 checked) in a 3,600 s slice each, run in parallel processes; proofs written as oracle-cert-1 and checked by v11.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_14_long SCRATCH WORK ID
Written by Opus (Claude Opus 5.5) for todo.md task S19-14.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-14-long')


def main(scratch, work, sid):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import cert, v11
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    raw = (Path(scratch) / 'w6' / 'src' / f'{sid}.cnf').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == led[sid]['sha256']
    cnf = [list(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 3600.0)
    except V93.Slice:
        r = None
    row = dict(id=sid, name=led[sid]['name'], v89=r[0] if r else 'timeout', v89_cpu=round(time.process_time() - t, 1))
    if r and r[0] == 'UNSAT':
        row.update(lines=len(r[1]), v11=v11(cert(work, f'long_{sid}', raw, r[1])))
    (OUT / f'{sid}.json').write_text(json.dumps(row, indent=1))
    print(json.dumps(row))


if __name__ == '__main__':
    main(*sys.argv[1:4])
