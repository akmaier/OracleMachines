"""Z20-11: where is the clock edge of the union's mod-3 route (transcript_onehot3) on Z3 Tseitin (Y20-10: linear, 5.94 s at
640 vertices; extrapolated ~1,100-1,200)? GENERATOR, PANEL AND PROTOCOL FROZEN HERE BEFORE ANY RUN.
Generator: Y20-10's tseitin3(n, seed) unchanged (seed strings 'y20-10:' + n + ':' + s, blinded 'y20-10:blind:' + hash).
Panel: n = 800, 960, 1120, 1280, 1440, 1600 vertices, seed 0 (6 sources, UNSAT by construction). Evaluate: v7k23, one
AE6.call each (10 s clock), v11 replay. For comparison (uncapped), V110.find(cnf, 3) (Z20-20's linear_modq builder) and a
v1 check of its certificate on the same bytes.
First miss reported.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_11_tseitin3_large WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-11.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/z20-11-tseitin3-large')


def main(work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_y20_10_tseitin3_family as Y10
    import experiments.claude_v110_random_3lin as V110
    work = Path(work)
    src, certs, lin = work / 'src', work / 'certs', work / 'lin'
    for d in (src, certs, lin):
        d.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (800, 960, 1120, 1280, 1440, 1600):
        cnf = [tuple(c) for c in Y10.tseitin3(n, 0)]
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'y20-10:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        p = src / f'{h[:16]}.cnf'
        p.write_bytes(raw)
        row = dict(name=h[:16], sha256=h, n=n, clauses=len(cnf), load=round(os.getloadavg()[0], 1))
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, h[:16])
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, h[:16], verifier='verifier/verify_certificate_v11.py')
        row['v7k23'] = r
        bl = [tuple(c) for c in __import__('verify_model').read_dimacs(raw)]
        t = time.process_time()
        c = V110.find(bl, 3)
        row['lin_find_cpu'] = round(time.process_time() - t, 2)
        if c is not None:
            gi = {tuple(g): i for i, g in enumerate(c['groups'])}
            verts = [[[gi[tuple(g)] for g in gs], local] for gs, local in c['vertices']]
            (lin / f'{h[:16]}.cnf').write_bytes(raw)
            cp = lin / f'{h[:16]}.cert.json'
            cp.write_text(json.dumps(dict(format='oracle-cert-1', kind='linear_modq', cnf_sha256=h, q=3, groups=c['groups'], vertices=verts, terms=c['terms'])))
            t = time.time()
            v = subprocess.run([sys.executable, 'verifier/verify_certificate.py', str(cp)], capture_output=True, text=True)
            row['lin_v1'] = dict(verified=json.loads(v.stdout.splitlines()[0]).get('verified') if v.stdout else None, wall=round(time.time() - t, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = lambda r: r['v7k23']['result'] == 'certified' and str(r['v7k23'].get('replay', '')).endswith('ok')
    miss = [r['n'] for r in rows if not ok(r)]
    (OUT / 'run.json').write_text(json.dumps(dict(decided=sum(ok(r) for r in rows), first_miss_n=miss[0] if miss else None, rows=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
