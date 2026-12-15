"""X246: where the routes stop on X75-transformed wphp, per encoding, k and n (growing-family bound).

The panels X202-X243 leave renamed wphp UNSAT uncertified at very different sizes per encoding: sinz / totalizer mostly
certify to n ~ 100 (family_shape / tree+canon), order fails at k = 3 from n = 40 on and alternates with successes, and
commander / bubble / adder fail at k >= 3 from n ~ 36-44 (shape+canon / tree_binary+canon when they certify). The row's
premise (n >= 100) is too narrow; here the whole grid is measured.
Grid: the six encodings x k = 2 / 3 / 4 x n = 32 / 48 / 64 / 80 / 96, UNSAT, X75-transformed (seed 'x246:'), one run each
with v7k21b's worker (X247; 10 s CPU) and its stage log: per attempt the route, result and route CPU. Reported per
(encoding, k): the largest n certified, the route that certified, and for the first uncertified n the stages that used
the clock (the attempt with the largest route CPU, and what the family / shape / tree routes reported). Certificates
are replayed by verifier v11.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x246_wphp_stops run WORK
Written by Opus (Claude Opus 5.5) for todo.md task X246.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x246-wphp-stops')
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
KS = (2, 3, 4)
NS = (32, 48, 64, 80, 96)


def build(enc, k, n):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_x75_class_invariance as X75
    gen = V72.wphp if enc in V72.ENC else V62.wphp
    return X75.transform(gen(k, n, False, enc), f'x246:wphp:{enc}:{k}:{n}')


def one(cfg, work):
    import experiments.claude_x207_replay_v8 as R
    enc, k, n = cfg
    cnf = build(enc, k, n)
    nv = max(abs(l) for c in cnf for l in c)
    raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
    d = Path(work)
    nm = f'{enc}_{k}_{n}'
    src = d / 'src' / f'{nm}.cnf'
    src.write_bytes(raw)
    certs = d / 'certs'
    for q in certs.glob(f'{nm}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x247_v7k21b', 'one', str(src), 'None', str(certs), nm],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    att = [dict(attempt=e['attempt'], result=e.get('result'), route_cpu=e.get('route_cpu'), cpu=e.get('cpu'), stage=e.get('stage')) for e in ev if 'attempt' in e]
    row = dict(enc=enc, k=k, n=n, clauses=len(cnf), sha256=hashlib.sha256(raw).hexdigest(),
               result=fin['final'] if fin else ('timeout' if pr.returncode in (-24, -9, 152, 137) else 'error'),
               route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0, attempts=att)
    if row['result'] == 'certified':
        row['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
    big = max((a for a in att if a['route_cpu'] is not None), key=lambda a: a['route_cpu'], default=None)
    row['largest_attempt'] = big
    return row


def run(work):
    OUT.mkdir(parents=True, exist_ok=True)
    for sub in ('src', 'certs'):
        (Path(work) / sub).mkdir(parents=True, exist_ok=True)
    cfgs = [(e, k, n) for e in ENCS for k in KS for n in NS]
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda c: one(c, work), cfgs))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r: r['result'] == 'certified'
    s = dict(configs=len(rows), certified=sum(map(ok, rows)), wrong=sum(r['result'] == 'wrong' for r in rows),
             replay_failures=[(r['enc'], r['k'], r['n']) for r in rows if ok(r) and not str(r.get('replay', '')).endswith('ok')],
             by={f'{e}_k{k}': dict(certified_n=[r['n'] for r in rows if (r['enc'], r['k']) == (e, k) and ok(r)],
                                   routes=sorted({r['route'] for r in rows if (r['enc'], r['k']) == (e, k) and ok(r)}),
                                   first_failed=next(({'n': r['n'], 'largest_attempt': r['largest_attempt'],
                                                       'attempts': [(a['attempt'], a['result'], a['route_cpu']) for a in r['attempts'] if (a['route_cpu'] or 0) > 0.3]}
                                                      for r in rows if (r['enc'], r['k']) == (e, k) and not ok(r)), None))
                 for e in ENCS for k in KS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
