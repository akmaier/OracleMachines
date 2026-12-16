"""Replay the twelve AC1 UNSAT certificates using X253's source generator convention."""
import collections
import concurrent.futures
import gzip
import hashlib
import json
from pathlib import Path
import random
import sys
import time

from experiments.claude_v89_fast_cdcl import cdcl
from experiments.claude_x253_heldout13 import dimacs
from verifier.verify_certificate import normalize, check_rup


def replay(entry):
    sid, digest, proof_lines, dest = entry
    n, index = map(int, sid.split('__')[1].split('_'))
    ratio = {164: 4.0, 200: 4.26}[n]
    rng = random.Random(f'x253:rand:{n}:{index}')
    clauses = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1,n+1),3)) for _ in range(round(ratio*n))]
    raw = dimacs(clauses)
    assert hashlib.sha256(raw).hexdigest() == digest
    start = time.process_time()
    verdict, lines = cdcl(clauses, collections.Counter())
    solved = time.process_time()
    assert verdict == 'UNSAT' and len(lines) == proof_lines and not lines[-1]
    checked, why = check_rup(normalize(clauses), lines)
    end = time.process_time()
    assert checked, why
    proof = ''.join(' '.join(map(str,line)) + ' 0\n' for line in lines).encode()
    (dest / (sid+'.rup.gz')).write_bytes(gzip.compress(proof,mtime=0))
    (dest / (sid+'.cnf')).write_bytes(raw)
    return dict(id=sid, sha256=digest, proof_sha256=hashlib.sha256(proof).hexdigest(), lines=len(lines),
                discovery_cpu=round(solved-start,3), check_cpu=round(end-solved,3),checked=checked)

if __name__ == '__main__':
    dest=Path(sys.argv[1])
    dest.mkdir(parents=True,exist_ok=True)
    rows=[json.loads(l) for l in Path('experiments/results/x253-heldout13/j3/run.jsonl').read_text().splitlines()]
    misses=[r for r in rows if r['family']=='random3' and all(r[a]['result']!='certified' for a in ['v7k23','v7j'])]
    ledger={r['sha256']:r for r in map(json.loads,open('experiments/results/ac1-random-misses/run.jsonl')) if r['arm']=='cdcl'}
    assert len(misses)==len(ledger)==12
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        jobs=[pool.submit(replay,(r['id'],r['sha256'],ledger[r['sha256']]['proof_lines'],dest)) for r in misses]
        for job in concurrent.futures.as_completed(jobs):
            print(json.dumps(job.result(),sort_keys=True),flush=True)
