"""T19-20: AC17's pebbling UNSAT h = 32 residual (68d5e8e0..., all union arms time out; AC17 reported CDCL at 5.7-5.8 s
outside the union) refuted with a checked proof: V89 on the frozen blinded bytes (D17-P**-A's rebuild,
PAWORK/ac17-lineages/src), 600 s slice, proof written as oracle-cert-1 and checked by v11.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_20_pebbling32 PAWORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-20.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-20-pebbling32')


def main(pawork, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import cert, v11
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    raw = (Path(pawork) / 'ac17-lineages' / 'src' / '68d5e8e0a8029057.cnf').read_bytes()
    man = {m['name']: m for m in json.loads(Path('experiments/results/ac17-lineages/manifest.json').read_text())}
    assert hashlib.sha256(raw).hexdigest() == man['68d5e8e0a8029057']['sha256']
    cnf = [list(c) for c in VM.read_dimacs(raw)]
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 600.0)
    except V93.Slice:
        r = None
    out = dict(source='68d5e8e0a8029057', clauses=len(cnf), v89=r[0] if r else 'timeout', v89_cpu=round(time.process_time() - t, 2))
    if r and r[0] == 'UNSAT':
        out.update(lines=len(r[1]), v11=v11(cert(work, 'peb32', raw, r[1])))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
