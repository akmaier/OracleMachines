"""AS11: AO7 follow-up -- (1) Golomb m = 11, L = 72 (SAT; AL4's encoding) blinded (seed 'as11:blind:' + canonical hash)
through the frozen union v7k23 (one 10 s clock, three calls, v11 replay); (2) m = 12, L = 85 (SAT; the optimal
12-mark length) by AM3's branch and bound in a 600 s slice, its ruler written as a model of AL4's golomb(12, 85) and
checked on every clause.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_as11_golomb_sat WORK
Written by Opus (Claude Opus 5.5) for todo.md task AS11.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/as11-golomb-sat')


def main(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_al4_golomb as AL4
    import experiments.claude_am3_golomb_sat as AM3
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    cnf = AL4.golomb(11, 72)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    p = work / 'golomb11_72.cnf'
    p.write_bytes(AC17.dimacs(AC17.blind(cnf, f'as11:blind:{ch}')))
    union = []
    for j in range(3):
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, f'g11_r{j}')
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, f'g11_r{j}', verifier='verifier/verify_certificate_v11.py')
        union.append(r)
        print(json.dumps(r), flush=True)
    out = dict(m11=dict(clauses=len(cnf), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), union=union))
    t = time.process_time()
    try:
        res = V93.run_slice(lambda: AM3.search(12, 85), 600.0)
    except V93.Slice:
        res = None
    cpu = round(time.process_time() - t, 2)
    m12 = dict(search_cpu=cpu, result='timeout' if res is None else ('found' if res[0] else 'none'))
    if res and res[0]:
        g = AL4.golomb(12, 85)
        val = AM3.model(12, 85, set(res[0]))
        m12.update(ruler=res[0], nodes=res[1], clauses=len(g), model_ok=all(any(val.get(abs(l)) == (l > 0) for l in c) for c in g))
    out.update(m12=m12, load=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
