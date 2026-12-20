"""R19-01: does AC17's pebbling UNSAT d9748eb3 (v67 8.93 s originally in v7k23; timeout on reproduction in D17-P14-C at
load 22-30) reproduce at load <= 8?
Source: the frozen blinded bytes (scratch d17pa/ac17-lineages/src/d9748eb30378b8eb.cnf), full sha256 checked against
AC17's manifest. Arms: AC17's three archived arms, v7k23 (x257), v7j (x125_policy_v7i), v7k23t (x251_php_table); each
called exactly as AC17.evaluate ('one' entry, 10 s clock, own process), three rounds with the arm order rotated per
round, certified artifacts replayed by verifier v11 (separate process). Load gate before every call: wait (15 s polls, at
most 600 s) until the 1-minute load is <= 8; load recorded before / after each call.
Verdict per arm: reproduced (3 / 3), load-dependent (1-2), not reproduced (0), with CPU and route per call, against the
archive (v7k23 v67 8.926 s, v7k23t v67 8.801 s, v7j cdcl 9.026 s).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_01_pebbling_low_load SRC_CNF WORK
Written by Opus (Claude Opus 5.5) for todo.md task R19-01.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/r19-01-pebbling-low-load')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7j': 'experiments.claude_x125_policy_v7i', 'v7k23t': 'experiments.claude_x251_php_table'}


def main(src, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x207_replay_v8 as R
    src, work = Path(src), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['name']: m for m in json.loads(Path('experiments/results/ac17-lineages/manifest.json').read_text())}
    nm = src.stem
    assert hashlib.sha256(src.read_bytes()).hexdigest() == man[nm]['sha256']
    arch = {json.loads(l)['name']: json.loads(l) for l in open('experiments/results/ac17-lineages/eval.jsonl')}[nm]
    order, rows = list(ARMS), []
    for rnd in range(3):
        for a in order[rnd:] + order[:rnd]:
            t = time.time()
            while os.getloadavg()[0] > 8 and time.time() - t < 600:
                time.sleep(15)
            wait = round(time.time() - t)
            tag = f'{nm}__{a}__{rnd}'
            for q in certs.glob(f'{tag}.*'):
                q.unlink()
            load0 = os.getloadavg()[0]
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', ARMS[a], 'one', str(src), 'None', str(certs), tag], capture_output=True, text=True)
            load1 = os.getloadavg()[0]
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            fin = next((e for e in ev if 'final' in e), None)
            r = dict(round=rnd, arm=a, gate_wait=wait, load=[round(load0, 2), round(load1, 2)], result=fin['final'] if fin else 'timeout',
                     route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0, answer=fin.get('answer') if fin else None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
            rows.append(r)
            print(json.dumps(r), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r['answer'] is False
    verdict = {}
    for a in ARMS:
        n = sum(ok(r) for r in rows if r['arm'] == a)
        verdict[a] = dict(decided=n, of=3, verdict='reproduced' if n == 3 else 'load-dependent' if n else 'not reproduced', archive=arch[a])
    s = dict(source=nm, sha256=man[nm]['sha256'], family=man[nm].get('family'), truth=man[nm].get('truth'), verdict=verdict, rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(verdict, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
