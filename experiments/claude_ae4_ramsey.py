"""AE4: an untouched family -- Ramsey 2-colourings of K_n's edges -- against the frozen union v7k23.

Family (no file in experiments/ mentioned Ramsey before this module; generator and blinding frozen in this commit
before any run): one variable per edge {i, j} of K_n (true = red);
  R3(n)  no monochromatic triangle: for every triangle (a v b v c) and (-a v -b v -c). Truth: SAT iff n <= 5 (R(3,3) = 6)
  R4(n)  no monochromatic K_4: for every 4-set, the two width-6 clauses. Truth: SAT for n <= 17 (R(4,4) = 18)
Sizes: R3 n = 3 .. 12, R4 n = 4 .. 12 (all SAT). Blinding: signed variable permutation + clause shuffle (seed
'ae4:blind:<family>:<n>'), file names by hash; truth read only by the evaluator. Arm: v7k23 (X257 worker), 10 s CPU,
certificates replayed by v11. Claim: v7k23 decides R3 at every n <= 12 and R4 up to n = 12. Host load recorded (AD9).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ae4_ramsey WORK
Written by Opus (Claude Opus 5.5) for todo.md task AE4.
"""
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/ae4-ramsey')


def ramsey(n, k):
    e = {p: i + 1 for i, p in enumerate(combinations(range(n), 2))}
    out = []
    for S in combinations(range(n), k):
        vs = [e[p] for p in combinations(S, 2)]
        out.append(tuple(vs))
        out.append(tuple(-v for v in vs))
    return out


def blind(cnf, seed):
    rng = random.Random(seed)
    nv = max(abs(l) for c in cnf for l in c)
    perm = list(range(1, nv + 1))
    rng.shuffle(perm)
    sg = {v: rng.choice((1, -1)) for v in range(1, nv + 1)}
    out = [tuple(sg[abs(l)] * perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c) for c in cnf]
    out = [tuple(rng.sample(c, len(c))) for c in out]
    rng.shuffle(out)
    return out


def main(work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    (d / 'certs').mkdir(parents=True, exist_ok=True)
    items = [('R3', n, 3, n <= 5) for n in range(3, 13)] + [('R4', n, 4, True) for n in range(4, 13)]
    rows = []
    load0 = os.getloadavg()
    for fam, n, k, truth in items:
        cnf = blind(ramsey(n, k), f'ae4:blind:{fam}:{n}')
        nv = max(abs(l) for c in cnf for l in c)
        raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        h = hashlib.sha256(raw).hexdigest()
        p = d / 'src' / f'{h[:16]}.cnf'
        p.write_bytes(raw)
        nm = h[:16]
        for q in (d / 'certs').glob(f'{nm}.*'):
            q.unlink()
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x257_cdcl_first', 'one', str(p), 'None', str(d / 'certs'), nm],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        fin = next((e for e in ev if 'final' in e), None)
        row = dict(family=fam, n=n, truth=truth, clauses=len(cnf), sha256=h, result=fin['final'] if fin else 'timeout',
                   route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0, answer=fin.get('answer') if fin else None)
        if row['result'] == 'certified':
            row['replay'] = R.replay(d / 'certs', nm, verifier='verifier/verify_certificate_v11.py')
            row['correct'] = row['answer'] == truth
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r.get('correct')
    s = dict(rows=rows, load=[load0, os.getloadavg()],
             R3_decided=[r['n'] for r in rows if r['family'] == 'R3' and ok(r)], R4_decided=[r['n'] for r in rows if r['family'] == 'R4' and ok(r)],
             first_miss={f: min((r['n'] for r in rows if r['family'] == f and not ok(r)), default=None) for f in ('R3', 'R4')},
             wrong=[(r['family'], r['n']) for r in rows if r['result'] == 'certified' and not r.get('correct')])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}))


if __name__ == '__main__':
    main(sys.argv[1])
