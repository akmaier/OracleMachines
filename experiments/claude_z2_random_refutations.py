"""Z2: the random-CNF complement as a measured certificate lower bound (growing-family bound, after X16 / Y4).

X16 / Y4: v7's W6 complement holds random 3-CNF UNSAT (random_200_2, random_250_{1, 2}), which no route certifies,
and V89 leaves undecided within 120 s. Resolution refutations of random 3-CNF at constant clause density are
exponential with high probability (Chvátal-Szemerédi 1988), and every certificate format here is RUP /
resolution-style. Measured here:
  inputs   fresh uniform random 3-CNF at clause ratio 4.26 (m = round(4.26 n), clauses of three distinct variables,
           random signs; seeds 'z2:n:s'), n in NS, S draws each; both verdicts recorded
  solve    V89 CDCL in a child process, wall cap CAP s; UNSAT -> its RUP trace written as an oracle-cert-1 'rup'
           certificate (lines, literals, bytes) and checked by verifier/verify_certificate.py (check CPU);
           SAT -> model checked by verify_model.py
  fit      log2(lines) and log2(check CPU) against n over the UNSAT draws (least squares); the n at which the
           fitted check CPU alone reaches the 10 s clock
Load note: lines and literals do not depend on machine load; CPU numbers do (recorded with the load).

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z2_random_refutations WORKDIR
  python3 -m experiments.claude_z2_random_refutations one CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task Z2.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/z2-random-refutations')
NS = (40, 60, 80, 100, 120, 140, 160, 180, 200, 220, 240)   # extended after a first run to n <= 160 predicted 10 s check CPU at n ~ 188
S = 4
CAP = 600


def gen(n, s):
    rng = random.Random(f'z2:{n}:{s}')
    m = round(4.26 * n)
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(m)]


def worker(cnf_path, outdir):
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import verify_certificate as VC
    import verify_model as VM
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    st, res = V89.cdcl(cnf, Counter())
    say(step='solved', status=st, solve_cpu=round(time.process_time() - t0, 3))
    out = Path(outdir)
    name = Path(cnf_path).stem
    (out / f'{name}.cnf').write_bytes(raw)
    if st == 'SAT':
        p = out / f'{name}.model.json'
        nv = max(abs(l) for c in cnf for l in c)
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v in range(1, nv + 1) if res.get(v)))))
        ok, why = VM.verify(p)
        say(final='model', verified=ok, reason=why)
        return
    proof = [list(c) for c in res]
    (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in proof))
    p = out / f'{name}.cert.json'
    p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
    t0 = time.process_time()
    ok, why = VC.verify(p)
    say(final='refutation', verified=ok, reason=why, lines=len(proof), literals=sum(len(c) for c in proof),
        bytes=(out / f'{name}.rup').stat().st_size, check_cpu=round(time.process_time() - t0, 3))
    (out / f'{name}.rup').unlink()


def call(path, d):
    t0 = time.time()
    try:
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_z2_random_refutations', 'one', str(path), str(d)],
                            capture_output=True, text=True, timeout=CAP)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    except subprocess.TimeoutExpired:
        return dict(result='cap', wall=CAP)
    fin = next((e for e in ev if 'final' in e), {})
    sol = next((e for e in ev if e.get('step') == 'solved'), {})
    return dict(result=fin.get('final', 'error'), verified=fin.get('verified'), solve_cpu=sol.get('solve_cpu'), lines=fin.get('lines'),
                literals=fin.get('literals'), bytes=fin.get('bytes'), check_cpu=fin.get('check_cpu'), wall=round(time.time() - t0, 1))


def fit(xs, ys):
    n = len(xs)
    if n < 2:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return dict(slope=b, intercept=my - b * mx)


def main(work):
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'out').mkdir(exist_ok=True)
    items = []
    for n in NS:
        for s in range(S):
            text = W6.dimacs([list(c) for c in gen(n, s)]).encode()
            p = work / 'src' / f'r3_{n}_{s}.cnf'
            p.write_bytes(text)
            items.append(dict(n=n, seed=s, m=round(4.26 * n), sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    load = Path('/proc/loadavg').read_text().split()[0] if Path('/proc/loadavg').exists() else subprocess.run(['uptime'], capture_output=True, text=True).stdout.strip()
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for it, r in zip(items, ex.map(lambda it: call(it['path'], work / 'out'), items)):
            row = dict({k: v for k, v in it.items() if k != 'path'}, **r)
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(row), flush=True)
    un = [r for r in rows if r['result'] == 'refutation' and r['verified']]
    fl = fit([r['n'] for r in un], [math.log2(r['lines']) for r in un]) if un else None
    fc = fit([r['n'] for r in un], [math.log2(max(r['check_cpu'], 1e-3)) for r in un]) if un else None
    cross = (math.log2(10) - fc['intercept']) / fc['slope'] if fc and fc['slope'] > 0 else None
    s = dict(load_at_start=load, by_n={n: dict(Counter(r['result'] for r in rows if r['n'] == n)) for n in NS},
             refutations=len(un), models=sum(r['result'] == 'model' and r['verified'] for r in rows),
             lines_fit_log2=fl, check_cpu_fit_log2=fc, check_cpu_reaches_10s_at_n=cross,
             lines_doubling_every_n=(1 / fl['slope']) if fl and fl['slope'] > 0 else None)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:4])
    else:
        main(sys.argv[1])
