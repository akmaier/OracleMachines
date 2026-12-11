"""X44: one clock with a recognize-and-construct step (after X21 / X31 / X36 / X41 / X43).

Policy 'construct_first', one cold process per source (RLIMIT_CPU = 10 s for
everything, as X1):
  1. construct (3.0 s slice): X46's recovery with X41's families (Sinz,
     totalizer, adder, bubble, commander, order): recognize weak-PHP
     structure and the generator family by sign-free key multisets, recover
     the sign flips, confirm by clause-multiset equality, emit the family's
     explicit certificate as oracle-cert-4 with signed refs (X43), and check
     it with verifier/verify_certificate_v4.py on the original bytes -- all
     inside the slice and the clock. Non-PHP sources are declined in
     milliseconds by the structure test.
  2. otherwise X1's w6order worker in the same process (w8 1.5 s -> v67 4.5 s
     -> CDCL), charged to the same 10 s clock.
Frozen in x44-construct-policy/manifest.json before the run (file hashes).
Inputs: W6's 3,500 (X1's full-panel order and groups). Comparator: X1's
w6order (3,415) on the same sources; the alias-guided upper bound from
X21 / X31 / X39.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x44_construct_policy freeze
  python3 -m experiments.claude_x44_construct_policy run W6DIR [JOBS]
  python3 -m experiments.claude_x44_construct_policy one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X44.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x44-construct-policy')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
FILES = ['experiments/claude_x44_construct_policy.py', 'experiments/claude_x46_shuffle_recovery.py',
         'experiments/claude_x41_renamed_heldout.py', 'experiments/claude_x43_signed_sharing.py',
         'experiments/claude_x1_one_clock.py', 'experiments/claude_x31_chain_constructions.py',
         'experiments/claude_x32_family_recognition.py', 'verifier/verify_certificate.py',
         'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def worker(cnf_path, truth, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT + 1))
    say(stage='import')
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x41_renamed_heldout as X41
    import experiments.claude_x43_signed_sharing as X43
    import experiments.claude_x46_shuffle_recovery as X46
    sys.path.insert(0, 'verifier')
    import verify_certificate_v4 as V4
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    X41.extend()
    t0 = time.process_time()
    say(stage='route_construct')
    try:
        res = V93.run_slice(lambda: X46.recover(cnf, want_g=True), 3.0)
    except (V93.Slice, TimeoutError):
        res = None
    except Exception as e:
        res = None
        say(attempt='construct', result='error', error=repr(e)[:200])
    if res is not None and res[0] is not None:
        body, G = res[0]
        cert = X43.signed_cert(body, G)
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-4', cnf_sha256=h, **cert)))
        say(stage='verify_construct')
        ok, why = V4.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if wrong else 'rejected'
        say(attempt='construct', result=r, answer=False, step=res[1].get('family'), kind='capacity_hall', reason=why,
            route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='construct', answer=False, sha256=h)
            return
    else:
        say(attempt='construct', result='slice' if res is None else 'declined', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x1_one_clock as X1
    X1.worker('w6order', cnf_path, truth, outdir, name)      # same process, same RLIMIT clock


def freeze():
    import experiments.claude_u1_union as U
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, policy='construct (3 s) -> X1 w6order', files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one(w6dir, grp, row):
    d = Path(w6dir) / 'certs_x44'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x44'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x44_construct_policy', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    st = [e for e in ev if 'stage' in e]
    out = dict(id=row['id'], group=grp, truth=row['truth'], w6_status=row['status'], wall=round(time.time() - t0, 2),
               attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), answer=fin.get('answer'), cpu=fin['cpu'])
    else:
        out.update(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', stage=st[-1]['stage'] if st else 'start',
                   cpu=float(LIMIT) if pr.returncode in (-24, -9, 152, 137) else None,
                   stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:])
    return out


def run(w6dir, jobs):
    import experiments.claude_u1_union as U
    import experiments.claude_x1_one_clock as X1
    man = json.loads(MANIFEST.read_text())
    for f, hh in man['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    log = OUT / 'run.jsonl'
    done = {json.loads(l)['id'] for l in log.open()} if log.exists() else set()
    items = [(g, r) for g, r in X1.inputs(w6dir, full=True) if r['id'] not in done]
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(lambda t: one(w6dir, *t), items):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    x1 = {r['id']: r for r in map(json.loads, open('experiments/results/x1-one-clock/run.jsonl')) if r['policy'] == 'w6order'}
    ok = lambda r: r['result'] == 'certified'
    s = dict(n=len(rows), certified=sum(ok(r) for r in rows), by_route=dict(Counter(r['route'] for r in rows if ok(r))),
             by_truth={t: sum(ok(r) and str(r['truth']) == t for r in rows) for t in ('True', 'False')},
             wrong=sum(r['result'] == 'wrong' for r in rows), errors=sum(r['result'] == 'error' for r in rows),
             x1_w6order=sum(x1[r['id']]['result'] == 'certified' for r in rows if r['id'] in x1),
             gained_vs_w6order=sum(ok(r) and x1.get(r['id'], {}).get('result') != 'certified' for r in rows),
             lost_vs_w6order=sum(not ok(r) and x1.get(r['id'], {}).get('result') == 'certified' for r in rows),
             cpu_total=round(sum(r['cpu'] or 0 for r in rows), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)
