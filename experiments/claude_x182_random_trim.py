"""X182: trimmed refutations for threshold random 3-CNF, and the 10 s frontier in n.

X173: UNSAT n = 200 threshold draws need V89 CDCL 4.4-71 s plus a v6 RUP check of 1.0-1.6 x that. Here, per UNSAT input:
V89 CDCL (300 s CPU), X54's trim (forward pass with reason tracking, backward reachability from the empty clause), and
v6's RUP check of both the raw and the trimmed refutation; each input in its own process.
Inputs: X173's 10 UNSAT draws (n = 200), and 10 draws each at n = 150 and n = 175 (ratio 4.26, round(4.26 n) clauses,
seed 'x182:r:<n>:<i>'); SAT draws (V89 model, checked against every clause) are reported but not trimmed.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x182_random_trim run
  python3 -m experiments.claude_x182_random_trim one ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X182.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x182-random-trim')
SLICE = 300
X173_UNSAT = ('x153_0', 'x153_3', 'x153_4', 'x153_7', 'x173_3', 'x173_6', 'x173_9', 'x173_10', 'x173_13', 'x173_15')


def draw(sid):
    if sid.startswith('x182'):
        _, n, i = sid.split('_')
        n = int(n)
        rng = random.Random(f'x182:r:{n}:{i}')
        return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(round(4.26 * n))]
    import experiments.claude_x173_random_residual as X173
    return X173.draw(sid)


def ids():
    return list(X173_UNSAT) + [f'x182_{n}_{i}' for n in (150, 175) for i in range(10)]


def one(sid):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (3 * SLICE, 3 * SLICE + 1))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate_v6 as V6
    cnf = draw(sid)
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), SLICE)
    except (V93.Slice, TimeoutError):
        r = None
    cd = time.process_time() - t
    base = dict(id=sid, n=max(abs(l) for c in cnf for l in c), clauses=len(cnf), cdcl_cpu=round(cd, 2))
    if not r:
        print(json.dumps(dict(base, result='timeout')))
        return
    if r[0] == 'SAT':
        ok = all(any(r[1].get(abs(l)) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(base, result='model' if ok else 'bad_model')))
        return
    proof = [list(c) for c in r[1]]
    if not proof or proof[-1]:
        proof.append([])
    t = time.process_time()
    ok_raw, _ = V6.check_rup(cnf, proof)
    chk_raw = time.process_time() - t
    t = time.process_time()
    tp = X54.trim([tuple(c) for c in cnf], proof)
    tr = time.process_time() - t
    t = time.process_time()
    ok_tr, why = V6.check_rup(cnf, tp)
    chk_tr = time.process_time() - t
    print(json.dumps(dict(base, result='refuted' if ok_raw and ok_tr else 'bad_proof', reason=why, lines=len(proof), trimmed_lines=len(tp),
                          check_raw_cpu=round(chk_raw, 2), trim_cpu=round(tr, 2), check_trimmed_cpu=round(chk_tr, 2),
                          total_raw=round(cd + chk_raw, 2), total_trimmed=round(cd + tr + chk_tr, 2))))


def run():
    OUT.mkdir(parents=True, exist_ok=True)

    def go(sid):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x182_random_trim', 'one', sid], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return ev[-1] if ev else dict(id=sid, result='error', stderr=pr.stderr[-300:])
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(go, ids()):
            r['sha256'] = hashlib.sha256(json.dumps(draw(r['id'])).encode()).hexdigest()
            rows.append(r)
            print(json.dumps(r), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ref = [r for r in rows if r['result'] == 'refuted']
    s = dict(results=Counter(r['result'] for r in rows), trim_ratio=round(sum(r['trimmed_lines'] for r in ref) / max(1, sum(r['lines'] for r in ref)), 3),
             by_n={})
    for n in (150, 175, 200):
        rs = [r for r in rows if r.get('n') == n or (n == 200 and not r['id'].startswith('x182'))]
        u = [r for r in rs if r['result'] == 'refuted']
        tot = sorted(r['total_raw'] for r in u)
        s['by_n'][n] = dict(inputs=len(rs), sat=sum(r['result'] == 'model' for r in rs), unsat=len(u), timeout=sum(r['result'] == 'timeout' for r in rs),
                            total_raw=tot, total_trimmed=sorted(r['total_trimmed'] for r in u),
                            within_10s_raw=sum(t <= 10 for t in tot), within_10s_trimmed=sum(r['total_trimmed'] <= 10 for r in u),
                            median_total_raw=tot[len(tot) // 2] if tot else None)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run()
    else:
        one(sys.argv[2])
