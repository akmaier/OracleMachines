"""Y20-22: where is the union's first miss on the eo_modq / eo_xor families (W20-23: complete_13 by eo_modq q = 3; W20-24:
exact4_renamed_161 by eo_xor)? GENERATORS, PANEL AND PROTOCOL FROZEN HERE BEFORE ANY RUN; manifest committed first.
Generators (the repository's own, unchanged): V101.complete(n) -- exact cover of n points by all triples (UNSAT iff
n % 3 != 0); V98.exact4(rng, n, False) -- exact cover of an odd universe of n points by 3n random 4-blocks (UNSAT, odd
universe); '_renamed' variants by V88.rename as V98 does. Sizes beyond W6's (complete_13; exact4 161):
  complete n = 14, 16, 17, 19, 20 (all UNSAT), plain and renamed
  exact4   n = 321, 641, 1281 (rng random.Random('y20-22:' + n)), plain and renamed
blinded as AC17 (seed 'y20-22:blind:' + canonical hash).
Evaluate: v7k23 (experiments.claude_x257_cdcl_first), one AE6.call each (10 s clock), v11 replay; route / CPU per size;
first miss per family.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y20_22_eo_scaling generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-22.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/y20-22-eo-scaling')


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_v101_count3 as V101
    import experiments.claude_v98_parity_heldout as V98
    V88 = V98.V88
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = [('complete', n, V101.complete(n)) for n in (14, 16, 17, 19, 20)]
    items += [('exact4', n, V98.exact4(random.Random(f'y20-22:{n}'), n, False)) for n in (321, 641, 1281)]
    man = []
    for fam, n, raw in items:
        for ren in (False, True):
            cnf = [tuple(c) for c in raw]
            if ren:
                cnf = [tuple(c) for c in V88.rename(cnf, f'y20-22:{fam}:{n}')]
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.dimacs(AC17.blind(cnf, f'y20-22:blind:{ch}'))
            h = hashlib.sha256(b).hexdigest()
            (d / f'{h[:16]}.cnf').write_bytes(b)
            man.append(dict(name=h[:16], sha256=h, family=fam + ('_renamed' if ren else ''), n=n, truth=False, n_clauses=len(cnf)))
            print(json.dumps(man[-1]), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    rows = []
    for m in json.loads((OUT / 'manifest.json').read_text()):
        r = AE6.call('experiments.claude_x257_cdcl_first', work / 'src' / f"{m['name']}.cnf", certs, m['name'])
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, m['name'], verifier='verifier/verify_certificate_v11.py')
        rows.append(dict(m, load=round(os.getloadavg()[0], 1), **r))
        print(json.dumps(rows[-1]), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    first = {}
    for r in rows:
        if not ok(r) and r['family'] not in first:
            first[r['family']] = r['n']
    (OUT / 'eval.json').write_text(json.dumps(dict(decided=sum(ok(r) for r in rows), sources=len(rows), first_miss=first,
                                                   wrong=[r['name'] for r in rows if ok(r) and r.get('answer') is not False], rows=rows), indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
