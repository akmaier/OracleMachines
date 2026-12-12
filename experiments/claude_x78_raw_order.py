"""X78: raw clause order versus X1's normalized CDCL route (unbiased test, after X71).

X71: on X70's 8 CDCL-decided sources (selected as fast in raw order),
V89 CDCL on the raw clause order was 1.8-26x faster than V89.route (which
applies physical_normalize first). Unbiased panel: every W6 source X59
certified by its final CDCL route, plus the 44 open after X59.
Arms, each in a cold process with RLIMIT_CPU = 10 s:
  raw        V89.cdcl on the clauses in file order
  norm       V89.cdcl on physical_normalize(clauses) (what V89.route runs)
  portfolio  raw for 2.0 s (V93 slice), then norm for the rest
Every answer is certified on the source bytes: SAT by verify_model, UNSAT by
the CDCL trace as a RUP proof checked by verifier/verify_certificate.py
(kind rup). The verification CPU is inside the 10 s.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x78_raw_order W6DIR
  python3 -m experiments.claude_x78_raw_order one ARM CNF OUTDIR   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X78.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x78-raw-order')
ARMS = ('raw', 'norm', 'portfolio')


def worker(arm, cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.cnf_occurrence_elimination import physical_normalize
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    norm = lambda: [tuple(c) for c in physical_normalize(cnf, Counter())]
    res, used = None, None
    if arm == 'raw':
        res, used = V89.cdcl(cnf, Counter()), 'raw'
    elif arm == 'norm':
        res, used = V89.cdcl(norm(), Counter()), 'norm'
    else:
        try:
            res, used = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 2.0), 'raw'
        except (V93.Slice, TimeoutError):
            res = None
        if res is None:
            res, used = V89.cdcl(norm(), Counter()), 'norm'
    solve = round(time.process_time() - t0, 3)
    name = Path(cnf_path).stem + '__' + arm
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    st, payload = res
    if st == 'SAT':
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in payload.items() if b))))
        ok, why = VM.verify(p)
    else:
        (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in payload))
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{name}.rup')))
        ok, why = VC.verify(p)
    print(json.dumps(dict(arm=arm, answer=st, used=used, certified=ok, reason=why, solve_cpu=solve,
                          cpu=round(time.process_time(), 3))), flush=True)


def call(arm, path, d):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x78_raw_order', 'one', arm, str(path), str(d)],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    if ev:
        return ev[-1]
    return dict(arm=arm, answer=None, certified=False, result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error',
                stderr=pr.stderr[-200:])


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(w6dir) / 'certs_x78'
    d.mkdir(exist_ok=True)
    x59 = [json.loads(l) for l in open('experiments/results/x59-combined-policy/run.jsonl')]
    ok59 = lambda r, a: r[a]['result'] == 'certified'
    ids = [r['id'] for r in x59 if r['x59'].get('route') == 'cdcl' and ok59(r, 'x59')] + \
          [r['id'] for r in x59 if not ok59(r, 'x59') and not ok59(r, 'x1')]
    src = {s['id']: s for s in json.loads((Path(w6dir) / 'sources.json').read_text())}

    def one(sid):
        p = Path(w6dir) / 'src' / f'{sid}.cnf'
        row = dict(id=sid, name=src[sid]['aliases'][0]['name'], truth=src[sid]['truth'])
        for a in ARMS:
            row[a] = call(a, p, d)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, ids))
    with (OUT / 'run.jsonl').open('w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    ok = lambda r, a: bool(r[a].get('certified'))
    wrong = sum(1 for r in rows for a in ARMS if r[a].get('answer') in ('SAT', 'UNSAT') and r['truth'] is not None
                and (r[a]['answer'] == 'SAT') != (r['truth'] is True))

    def paired(a, b):
        plus = sum(ok(r, a) and not ok(r, b) for r in rows)
        minus = sum(ok(r, b) and not ok(r, a) for r in rows)
        n = plus + minus
        p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
        return dict(only_first=plus, only_second=minus, sign_test_p=p)
    both = [(r['raw']['solve_cpu'], r['norm']['solve_cpu']) for r in rows if ok(r, 'raw') and ok(r, 'norm')]
    ratios = sorted(b / max(a, 1e-3) for a, b in both)
    s = dict(n=len(rows), certified={a: sum(ok(r, a) for r in rows) for a in ARMS},
             by_truth={a: dict(Counter(str(r['truth']) for r in rows if ok(r, a))) for a in ARMS},
             raw_vs_norm=paired('raw', 'norm'), portfolio_vs_norm=paired('portfolio', 'norm'), portfolio_vs_raw=paired('portfolio', 'raw'),
             norm_over_raw_cpu=dict(n=len(ratios), median=ratios[len(ratios) // 2], p10=ratios[len(ratios) // 10],
                                    p90=ratios[int(0.9 * len(ratios))]) if ratios else None,
             uncertified_answers=sum(1 for r in rows for a in ARMS if r[a].get('answer') and not ok(r, a)),
             wrong=wrong)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    else:
        main(sys.argv[1])
