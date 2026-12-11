"""X47: construct step behind a linear-cost pre-filter (after X44 / X50 / X51).

X44 lost 44 sources because the construct step spent its full 3 s slice on
108 large non-PHP CNFs: X32.structure passes them with n = 2 components and
odd m, so X46 regenerates every family at k = (m - 1) / 2 (hundreds).
Pre-filter (one pass over the clauses after W84's pigeon family and the
component union-find that X32.structure already computes):
  P1  n >= 2, (m - 1) % n == 0 and k = (m - 1) / n <= KMAX (= 8)
  P2  every pigeon clause has exactly n literals, one in each component
  P3  every component holds exactly m pigeon literals and the same number
      of non-pigeon clauses, and the non-pigeon clauses fill all n of them
Only sources passing P1-P3 go to X46's recovery (then oracle-cert-4 / v4).

Policy 'prefilter_construct' (one cold process, RLIMIT_CPU = 10 s):
  pre-filter -> if passed: construct with a 5.0 s slice (W6's construct
  certificates took <= 4.2 s in X44) -> X1 w6order on the same clock.
Deviation from the row's sketch (construct after w8 at 1.0 s): with the
pre-filter, only PHP-shaped sources reach construct, and X44 / X51 show
construct needs up to 4.2 s on W6, so a 1.0 s slice would forfeit it.
Run paired and interleaved with X1 w6order (X33 rule), 3 jobs, on W6's 3,500;
frozen in x47-prefiltered-construct/manifest.json before the run.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x47_prefiltered_construct freeze
  python3 -m experiments.claude_x47_prefiltered_construct run W6DIR
  python3 -m experiments.claude_x47_prefiltered_construct one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X47.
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

OUT = Path('experiments/results/x47-prefiltered-construct')
MANIFEST = OUT / 'manifest.json'
LIMIT = 10
KMAX = 8
SLICE = 5.0
FILES = ['experiments/claude_x47_prefiltered_construct.py', 'experiments/claude_x46_shuffle_recovery.py',
         'experiments/claude_x41_renamed_heldout.py', 'experiments/claude_x43_signed_sharing.py',
         'experiments/claude_x1_one_clock.py', 'experiments/claude_x44_construct_policy.py',
         'experiments/claude_w84_pigeon_orientation.py', 'verifier/verify_certificate.py',
         'verifier/verify_certificate_v4.py', 'verifier/verify_model.py']


def say(**kw):
    print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)


def prefilter(cnf):
    import experiments.claude_w84_pigeon_orientation as W84
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    rest = [c for c in cnf if tuple(c) not in famset]
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    m = len(fam)
    comps = {find(abs(l)) for c in fam for l in c}
    n = len(comps)
    if n < 2 or (m - 1) % n or not 1 <= (m - 1) // n <= KMAX:
        return False, 'P1'
    lits = Counter()
    for c in fam:
        cs = [find(abs(l)) for l in c]
        if len(c) != n or len(set(cs)) != n:
            return False, 'P2'
        lits.update(cs)
    if any(v != m for v in lits.values()):
        return False, 'P3'
    per = Counter(find(abs(c[0])) for c in rest)
    if set(per) != comps or len(set(per.values())) != 1:
        return False, 'P3'
    return True, None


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
    t0 = time.process_time()
    say(stage='prefilter')
    try:
        ok, why = prefilter(cnf)
    except Exception as e:
        ok, why = False, repr(e)[:100]
    say(attempt='prefilter', result='passed' if ok else 'declined', reason=why, route_cpu=round(time.process_time() - t0, 3))
    if ok:
        X41.extend()
        t0 = time.process_time()
        say(stage='route_construct')
        try:
            res = V93.run_slice(lambda: X46.recover(cnf, want_g=True), SLICE)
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
            okv, whyv = V4.verify(p)
            wrong = truth == 'True'
            r = 'certified' if okv and not wrong else 'wrong' if wrong else 'rejected'
            say(attempt='construct', result=r, answer=False, step=res[1].get('family'), kind='capacity_hall', reason=whyv,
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
    MANIFEST.write_text(json.dumps(dict(limit=LIMIT, kmax=KMAX, slice=SLICE, policy='prefilter -> construct (5 s) -> X1 w6order; paired with X1 w6order',
                                        files={f: U.file_hash(f) for f in FILES}), indent=1))
    print(MANIFEST.read_text())


def one_x47(w6dir, grp, row):
    d = Path(w6dir) / 'certs_x47'
    d.mkdir(exist_ok=True)
    name = f'{row["id"]}__x47'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x47_prefiltered_construct', 'one',
                         str(Path(w6dir) / 'src' / f'{row["id"]}.cnf'), str(row['truth']), str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    st = [e for e in ev if 'stage' in e]
    out = dict(attempts=[{k: v for k, v in e.items() if k != 'stage'} for e in ev if 'attempt' in e])
    if fin:
        out.update(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    else:
        to = pr.returncode in (-24, -9, 152, 137)
        out.update(result='timeout' if to else 'error', stage=st[-1]['stage'] if st else 'start',
                   cpu=float(LIMIT) if to else None, stderr=None if to else pr.stderr[-300:])
    return out


def pair(w6dir, i, grp, row):
    import experiments.claude_x1_one_clock as X1
    first = 'x47' if i % 2 == 0 else 'x1'
    res = {}
    for a in ((first, 'x1' if first == 'x47' else 'x47')):
        if a == 'x47':
            res['x47'] = one_x47(w6dir, grp, row)
        else:
            r = X1.one(w6dir, grp, row, 'w6order')
            res['x1'] = dict(result=r['result'], route=r.get('route'), cpu=r.get('cpu'))
    return dict(id=row['id'], group=grp, truth=row['truth'], first=first, **res)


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
    pf = sorted(r['x47']['attempts'][0]['route_cpu'] for r in rows if r['x47']['attempts'] and r['x47']['attempts'][0]['attempt'] == 'prefilter')
    s = dict(n=len(rows), x47=sum(ok(r, 'x47') for r in rows), x1=sum(ok(r, 'x1') for r in rows),
             x47_only=sum(ok(r, 'x47') and not ok(r, 'x1') for r in rows), x1_only=sum(ok(r, 'x1') and not ok(r, 'x47') for r in rows),
             x47_by_route=dict(Counter(r['x47']['route'] for r in rows if ok(r, 'x47'))),
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ('x1', 'x47')),
             errors=sum(r[a]['result'] == 'error' for r in rows for a in ('x1', 'x47')),
             prefilter_passed=sum(any(a.get('attempt') == 'prefilter' and a['result'] == 'passed' for a in r['x47']['attempts']) for r in rows),
             prefilter_cpu=dict(median=pf[len(pf) // 2], p90=pf[int(0.9 * len(pf))], p99=pf[int(0.99 * len(pf))], max=pf[-1]) if pf else None,
             construct_slices=sum(any(a.get('attempt') == 'construct' and a['result'] == 'slice' for a in r['x47']['attempts']) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'freeze':
        freeze()
    else:
        run(sys.argv[2])
