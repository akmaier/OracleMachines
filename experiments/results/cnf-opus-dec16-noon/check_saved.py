"""Recheck saved AC1 proofs on their own source bytes and falsify them on SAT controls."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor

from verifier.verify_model import read_dimacs
from verifier.verify_certificate import normalize,check_rup

HERE = Path(__file__).resolve().parent

def check(row):
    sid=row['id']
    raw=(HERE/'proofs'/(sid+'.cnf')).read_bytes()
    proof=gzip.decompress((HERE/'proofs'/(sid+'.rup.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest()==row['sha256']
    assert hashlib.sha256(proof).hexdigest()==row['proof_sha256']
    lines=[list(map(int,line.split())) for line in proof.splitlines()]
    assert len(lines)==row['lines'] and all(line and line[-1]==0 and 0 not in line[:-1] for line in lines)
    lines=[line[:-1] for line in lines]
    assert lines[-1]==[] and all(lines[:-1])
    formula=normalize(read_dimacs(raw))
    assert check_rup(formula,lines)[0]
    # All-true satisfies this subset. The same proof must fail on it.
    sat_control=[c for c in formula if any(lit>0 for lit in c)]
    assert len(sat_control)<len(formula) and not check_rup(sat_control,lines)[0]
    assert not check_rup(formula,[[]])[0]
    return dict(id=sid,sha256=row['sha256'],positive=True,sat_control_rejected=True,bare_empty_rejected=True)

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(check,map(json.loads,(HERE/'proof-audit.jsonl').read_text().splitlines())))
    print(json.dumps(sorted(rows,key=lambda r:r['id']),indent=2))
