"""Replay the four frozen AC14 arms on every panel row in the original order."""
from pathlib import Path
from hashlib import sha256
import json
import sys
from experiments import claude_ac14_mixed_ablation as ablation
from experiments.claude_x253_heldout13 import dimacs

def run(out):
    # Capture the actual original clauses at dispatch, keeping all four arms and their clocks intact.
    original_arm = ablation.arm
    def capture(arm,cnf):
        nonlocal digest
        if arm == ablation.ARMS[0]:
            digest = sha256(dimacs(cnf)).hexdigest()
        return original_arm(arm,cnf)
    digest = None
    ablation.arm = capture
    archived = [json.loads(l) for l in open('experiments/results/ac14-mixed-ablation/run.jsonl')]
    with out.open('w') as stream:
        for i,line in enumerate(open('experiments/results/ac4-mixed-chain/run.jsonl')):
            row = ablation.one((i,json.loads(line)))
            assert all(row[k] == archived[i][k] for k in ('s','t','pattern','pres','control','tag','set'))
            row['sha256']=digest
            row['archived_results']={a:archived[i][a]['result'] for a in ablation.ARMS}
            print(json.dumps(row),file=stream,flush=True)
if __name__ == '__main__':
    run(Path(sys.argv[1]))
