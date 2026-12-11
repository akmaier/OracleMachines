"""X59: the combined one-clock policy on all of W6 (after X47 / X48 / X56 / X57).

One cold process per source, RLIMIT_CPU = 10 s for everything:
  1 sat-shape -> pair-first        X57 (pair 5.5 s, any 1.0 s; model checked)
  2 P0 -> X47 pre-filter           X56 / X47 (decline -> step 5)
  3 construct                      X47 (X46 recovery + X41 families, 5.0 s,
                                   oracle-cert-4, v4)
  4 shape                          X48 generator-free single-proof construct
                                   (3.0 s slice, oracle-cert-4, v4); only
                                   after the pre-filter passed and construct
                                   did not certify
  5 X1 w6order                     w8 1.5 s -> v67 4.5 s -> CDCL, rest of clock
Paired and interleaved with X1 w6order (arm order alternates by source), 3
jobs, on W6's 3,500. Frozen in x59-combined-policy/manifest.json.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x59_combined_policy freeze
  python3 -m experiments.claude_x59_combined_policy run W6DIR
  python3 -m experiments.claude_x59_combined_policy one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X59.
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

OUT = Path('experiments/results/x59-combined-policy')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x59_combined_policy.py', 'experiments/claude_x57_pair_first_route.py',
         'experiments/claude_x53_pair_first_revise.py', 'experiments/claude_x56_p0_prefilter.py',
         'experiments/claude_x47_prefiltered_construct.py', 'experiments/claude_x48_shape_construct.py',
         'experiments/claude_x46_shuffle_recovery.py', 'experiments/claude_x41_renamed_heldout.py',
         'experiments/claude_x43_signed_sharing.py', 'experiments/claude_x1_one_clock.py',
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
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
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
        say(attempt='sat_shape', result='passed')
        for mode, sl in (('pair', 5.5), ('any', 1.0)):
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
        if ok:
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
            res = sliced(lambda: X48.construct(cnf), 3.0)
            if res is not None and res[0] is not None:
                if finish_cert('shape', res[0], t0):
                    return
            else:
                say(attempt='shape', result='slice' if res is None else 'declined',
                    stage=(res or (None, {}))[1].get('stage'), route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x1_one_clock as X1                     # 5
    X1.worker('w6order', cnf_path, truth, outdir, name)


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='sat-shape/pair-first -> P0 -> prefilter -> construct 5 s -> shape 3 s -> X1 w6order; paired with X1 w6order',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x59(w6dir, row):
    d = Path(w6dir) / 'certs_x59'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x59'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x59_combined_policy', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    out = dict(attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    else:
        to = pr.returncode in (-24, -9, 152, 137)
        out.update(result='timeout' if to else 'error', cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])
    return out


def pair(w6dir, i, grp, row):
    import experiments.claude_x1_one_clock as X1
    res = {}
    for a in (('x59', 'x1') if i % 2 == 0 else ('x1', 'x59')):
        if a == 'x59':
            res['x59'] = one_x59(w6dir, row)
        else:
            r = X1.one(w6dir, grp, row, 'w6order')
            res['x1'] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
    return dict(id=row['id'], group=grp, truth=row['truth'], **res)


def run(w6dir):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    man = json.loads(MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()
    items = [(i, g, r) for i, (g, r) in enumerate(X1.inputs(w6dir, full=True)) if r['id'] not in done]
    with ThreadPoolExecutor(3) as ex, log.open('a') as f:
        for row in ex.map(lambda t: pair(w6dir, *t), items):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    ok = lambda r, a: r[a]['result'] == 'certified'
    plus = sum(ok(r, 'x59') and not ok(r, 'x1') for r in rows)
    minus = sum(ok(r, 'x1') and not ok(r, 'x59') for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), x59=sum(ok(r, 'x59') for r in rows), x1=sum(ok(r, 'x1') for r in rows), x59_only=plus, x1_only=minus,
             sign_test_p=p, x59_by_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59'))),
             gains_by_route=dict(Counter(r['x59']['route'] for r in rows if ok(r, 'x59') and not ok(r, 'x1'))),
             losses_by_group=dict(Counter(r['group'] for r in rows if ok(r, 'x1') and not ok(r, 'x59'))),
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('x1', 'x59')),
             errors=sum(r[a]['result'] == 'error' for r in rows for a in ('x1', 'x59')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
