"""S19-07: are v7k25's matching models the only reason AG1's five wphp SAT sources (02583, 02807, 02871, 02895, 02903)
fit (D17-02)? Each source (regenerated W6 bytes, sha256 checked against AG1) under v7k23, v7k23t, v7k25 and v7k27, one
AE6.call each at recorded load, v11 / verify_model replay.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_07_wphp_sat SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task S19-07.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/s19-07-wphp-sat')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table',
        'v7k25': 'experiments.claude_af12_v7k25', 'v7k27': 'experiments.claude_at6_v7k27'}
IDS = ('02583', '02807', '02871', '02895', '02903')


def main(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    rows = []
    for k, i in enumerate(IDS):
        p = scratch / 'w6' / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256']
        order = list(ARMS)
        for a in order[k % 4:] + order[:k % 4]:
            load = round(os.getloadavg()[0], 2)
            r = AE6.call(ARMS[a], p, certs, f'{i}__{a}')
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f'{i}__{a}', verifier='verifier/verify_certificate_v11.py')
            rows.append(dict(id=i, name=led[i]['name'], arm=a, load=load, **r))
            print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
