"""X79: consolidated frozen one-clock policy v2 (after X59 / X64 / X72 / X73 / X74 / X78).

X59's worker, composed anew in this file with the measured changes:
  - one DIMACS parse shared by every stage (X64)
  - pair-first 'pair' slice 3.0 s instead of 5.5 s on low-coverage sources
    (X68's guard; X72)
  - sources that X47's pre-filter declines only for P3 (unequal holes,
    mixed encodings) go on to construct / shape (X74)
  - shape step = X73's tree-counter shape classes with X54 trimming, 5.0 s
    (X73 / X74) instead of X48's single-class construct, 3.0 s
  - X1's plan ends with raw-order V89 CDCL for 2.0 s, then the normalized
    route for the rest (X78)
The frozen modules it calls are unchanged; X1.decide / X1.PLANS and
verify_model.read_dimacs are extended inside the worker process only.
Paired and interleaved with X59's worker on W6's 3,500 (3 jobs), in venv2.
Frozen in x79-policy-v2/manifest.json.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x79_policy_v2 freeze
  python3 -m experiments.claude_x79_policy_v2 run W6DIR
  python3 -m experiments.claude_x79_policy_v2 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X79.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from math import comb
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x79-policy-v2')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x79_policy_v2.py', 'experiments/claude_x59_combined_policy.py', 'experiments/claude_x57_pair_first_route.py',
         'experiments/claude_x53_pair_first_revise.py', 'experiments/claude_x56_p0_prefilter.py', 'experiments/claude_x47_prefiltered_construct.py',
         'experiments/claude_x68_sat_shape_guard.py', 'experiments/claude_x73_counter_choice.py', 'experiments/claude_x54_trimmed_hole_proof.py',
         'experiments/claude_x60_shape_classes.py', 'experiments/claude_x46_shuffle_recovery.py', 'experiments/claude_x41_renamed_heldout.py',
         'experiments/claude_x43_signed_sharing.py', 'experiments/claude_x1_one_clock.py', 'experiments/claude_v89_fast_cdcl.py',
         'verifier/verify_certificate.py', 'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def worker(cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x41_renamed_heldout as X41
    import experiments.claude_x43_signed_sharing as X43
    import experiments.claude_x46_shuffle_recovery as X46
    import experiments.claude_x47_prefiltered_construct as X47
    import experiments.claude_x48_shape_construct as X48
    import experiments.claude_x53_pair_first_revise as X53
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x57_pair_first_route as X57
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    import experiments.claude_x68_sat_shape_guard as X68
    import experiments.claude_x73_counter_choice as X73
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)                                      # X64: one parse for every stage
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)

    def sliced(fn, s):
        try:
            return V93.run_slice(fn, s)
        except (V93.Slice, TimeoutError):
            return None
        except Exception as e:
            say(error=repr(e)[:200])
            return None

    def finish_cert(route, cert, t0):
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
        ok, why = V4.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if wrong else 'rejected'
        say(attempt=route, result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=False, sha256=h)
            return True
        return False
    if X57.sat_shape(cnf):                                            # 1
        low = not X68.guard(cnf)                                      # X72: shorter pair slice on low-coverage sources
        say(attempt='sat_shape', result='passed', low_coverage=low)
        for mode, sl in (('pair', 3.0 if low else 5.5), ('any', 1.0)):
            X53.SEED_MODE = mode
            t0 = time.process_time()
            model = sliced(lambda: X53.solve(cnf, Counter(), random.Random(57)), sl)
            if model is None:
                say(attempt=f'pair_first_{mode}', result='none', route_cpu=round(time.process_time() - t0, 3))
                continue
            (out / f'{name}.cnf').write_bytes(raw)
            p = out / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
            ok, why = VM.verify(p)
            wrong = truth == 'False'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt=f'pair_first_{mode}', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route=f'pair_first_{mode}', answer=True, sha256=h)
                return
            break
    ok, why = X56.p0(cnf)                                             # 2
    say(attempt='p0', result='passed' if ok else 'declined', reason=why)
    if ok:
        t0 = time.process_time()
        try:
            ok, why = X47.prefilter(cnf)
        except Exception as e:
            ok, why = False, repr(e)[:100]
        say(attempt='prefilter', result='passed' if ok else 'declined', reason=why, route_cpu=round(time.process_time() - t0, 3))
        if ok or why == 'P3':                                         # X74: unequal holes go on to construct / shape classes
            X41.extend()                                              # 3
            t0 = time.process_time()
            res = sliced(lambda: X46.recover(cnf, want_g=True), 5.0)
            if res is not None and res[0] is not None:
                body, G = res[0]
                if finish_cert('construct', X43.signed_cert(body, G), t0):
                    return
            else:
                say(attempt='construct', result='slice' if res is None else 'declined', route_cpu=round(time.process_time() - t0, 3))
            t0 = time.process_time()                                  # 4
            res = sliced(lambda: X73.construct(cnf, 'tree'), 5.0)      # X73 / X74: tree-counter shape classes, 5 s
            if res is not None and res[0] is not None:
                if finish_cert('shape', res[0], t0):
                    return
            else:
                say(attempt='shape', result='slice' if res is None else 'declined',
                    stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x1_one_clock as X1                     # 5
    import experiments.claude_v89_fast_cdcl as V89
    decide = X1.decide

    def decide_v2(route, c, work):                                    # X78: raw-order CDCL before the normalized route
        if route == 'rawcdcl':
            st, res = V89.cdcl([tuple(x) for x in c], work)           # X1 records this call's trace for the RUP emission
            if st == 'SAT':
                return True, {abs(l): res.get(abs(l), False) for x in c for l in x}, 'cdcl_sat'
            return (False, None, 'cdcl_unsat') if st == 'UNSAT' else (None, None, None)
        return decide(route, c, work)
    X1.decide = decide_v2
    X1.PLANS['v2'] = [('w8', 1.5), ('v67', 4.5), ('rawcdcl', 2.0), ('cdcl', None)]
    X1.worker('v2', cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='v2: X59 + one parse + low-coverage pair slice 3 s + P3 admission + tree shape classes 5 s + raw-first CDCL; paired with X59',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x79(pdir, row):
    d = Path(pdir) / 'certs_x79'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x79'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x79_policy_v2', 'one',
                         str(Path(pdir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])


def run(w6dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    import experiments.claude_x59_combined_policy as X59
    for m in (MANIFEST, X59.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()
    items = [(i, g, r) for i, (g, r) in enumerate(X1.inputs(w6dir, full=True)) if r['id'] not in done]

    def pair(t):
        i, g, r = t
        res = {}
        for a in (('x79', 'x59') if i % 2 == 0 else ('x59', 'x79')):
            if a == 'x79':
                res[a] = one_x79(w6dir, r)
            else:
                x = X59.one_x59(w6dir, r)
                res[a] = dict(result=x['result'], route=x.get('route'), cpu=x.get('cpu'))
        return dict(id=r['id'], group=g, truth=r['truth'], **res)
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for row in ex.map(pair, items):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    ok = lambda r, a: r[a]['result'] == 'certified'
    plus = sum(ok(r, 'x79') and not ok(r, 'x59') for r in rows)
    minus = sum(ok(r, 'x59') and not ok(r, 'x79') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), x79=sum(ok(r, 'x79') for r in rows), x59=sum(ok(r, 'x59') for r in rows), x79_only=plus, x59_only=minus,
             sign_test_p=p, x79_routes=dict(Counter(r['x79']['route'] for r in rows if ok(r, 'x79'))),
             gains_by_route=dict(Counter(r['x79']['route'] for r in rows if ok(r, 'x79') and not ok(r, 'x59'))),
             losses_by_x59_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59') and not ok(r, 'x79'))),
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('x59', 'x79')),
             errors=sum(r[a]['result'] == 'error' for r in rows for a in ('x59', 'x79')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
