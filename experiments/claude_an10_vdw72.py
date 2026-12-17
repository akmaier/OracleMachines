"""AN10: SAT recovery for AJ4's W(4, 6) n = 72 by unrestricted search with a larger budget -- V89 CDCL (600 s CPU) and
X109's probSAT (600 s CPU, seed 'an10'), each on AI4's canonical vdw(4, 6; 72); a found colouring is checked on every
canonical clause and, through AC17.blind's signed permutation (AJ4's seed), on AJ4's blinded source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an10_vdw72
Written by Opus (Claude Opus 5.5) for todo.md task AN10.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/an10-vdw72')


def check(cnf, model):
    import experiments.claude_ac17_lineages as AC17
    canon = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
    seed = f'aj4:blind:{ch}'
    b = AC17.blind(cnf, seed)
    rng = random.Random(seed)
    nv = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
    bv = {perm[v - 1]: (model.get(v, False) if sg[v] == 1 else not model.get(v, False)) for v in range(1, nv + 1)}
    return canon, all(any(bv[abs(l)] == (l > 0) for l in c) for c in b)


def main():
    import experiments.claude_ai4_van_der_waerden as AI4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x109_local_search as X109
    OUT.mkdir(parents=True, exist_ok=True)
    cnf = AI4.vdw(4, 6, 72)
    out = {}
    for name, fn in (('cdcl', lambda: V89.cdcl([list(c) for c in cnf], Counter())),
                     ('probsat', lambda: X109.probsat([tuple(c) for c in cnf], random.Random('an10')))):
        t = time.process_time()
        try:
            r = V93.run_slice(fn, 600.0)
        except V93.Slice:
            r = None
        cpu = round(time.process_time() - t, 1)
        model = None
        if r is None:
            row = dict(cpu=cpu, result='timeout')
        elif name == 'cdcl':
            row = dict(cpu=cpu, result=r[0])
            model = r[1] if r[0] == 'SAT' else None
        else:                                            # probsat returns (model, flips) when it finds a model
            row = dict(cpu=cpu, result='SAT', flips=r[1])
            model = r[0]
        if model is not None:
            row['colouring'] = ''.join('1' if model.get(i) else '0' for i in range(1, 73))
            row['canonical_ok'], row['blinded_ok'] = check(cnf, model)
        out[name] = row
        print(name, json.dumps(row), flush=True)
    out['load'] = os.getloadavg()
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
