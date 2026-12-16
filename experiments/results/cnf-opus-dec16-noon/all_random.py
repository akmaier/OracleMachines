"""Regenerate the complete X253 random stratum and run the existing matched AC2 harness."""
import hashlib
import json
from pathlib import Path
import random
import sys

from experiments import claude_ac2_x257_parent as comparison
from experiments.claude_x253_heldout13 import dimacs

def main(root):
    target=root/'regenerated'/'src'
    target.mkdir(parents=True,exist_ok=True)
    rows=list(map(json.loads,open('experiments/results/x253-heldout13/j3/run.jsonl')))
    for row in rows:
        if row['family']!='random3':
            continue
        n,i=map(int,row['id'].split('__')[1].split('_'))
        rng=random.Random(f'x253:rand:{n}:{i}')
        raw=dimacs([tuple(v if rng.random()<0.5 else -v for v in rng.sample(range(1,n+1),3)) for _ in range(round(n*{164:4.,200:4.26}[n]))])
        assert hashlib.sha256(raw).hexdigest()==row['sha256']
        (target/(row['id']+'.cnf')).write_bytes(raw)
    comparison.OUT=root/'paired'
    comparison.run(target.parent,root/'paired-work')

if __name__=='__main__':
    main(Path(sys.argv[1]))
