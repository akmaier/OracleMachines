"""X3: which original SAT sources benefit from structure?

Sources (all satisfiable by checked truth):
  w24       W24's SAT panel (226 sources, W24's prepared directory)
  w5_open   the unique SAT presentations V67 left unresolved (W5's classify
            rows with truth True, re-derived from V67.items() by hash; 58)
  w5_near   W5's growing-family SAT near-misses: weak PHP(kn, n) under
            Sinz / totalizer / bubble, k = 2, 3, n = 8 .. 64, original,
            signed-renamed and clause-shuffled (seed 5005 as W5)
Arms, each ONE cold process (RLIMIT_CPU = 10 s, import, search and the
model check on the source's original bytes all inside):
  lift      W5's structural model lift (holes, greedy capacity, b-matching,
            CDCL completes the auxiliaries)
  match     X6's matching model (pigeon family, hole components, capacity
            probe, max-flow, per-hole auxiliary solve)
  cdcl      V89 CDCL alone
  dispatch  W34's frozen route (manifest hashes checked by the driver)
A proposed model that fails the check is reported with its first falsified
clause (index and literals). Reported: certified per arm and source group,
structural-only witnesses (lift or match certified, cdcl and dispatch not),
failed lifts (declined or invalid), source-level losses of the dispatch
against CDCL alone, CPU.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x3_sat_structure prepare W24DIR WORKDIR
  python3 -m experiments.claude_x3_sat_structure run WORKDIR [JOBS]
  python3 -m experiments.claude_x3_sat_structure one ARM CNF OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X3.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x3-sat-structure')
ARMS = ('lift', 'match', 'cdcl', 'dispatch')


def worker(arm, cnf_path, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    work = Counter()
    print(json.dumps(dict(stage='search', cpu=round(time.process_time(), 3))), flush=True)
    if arm == 'lift':
        import experiments.claude_w5_growing_family as W5
        ans, model = W5.lift_route(cnf, work)
    elif arm == 'match':
        import experiments.claude_x6_sat_siblings as X6
        model, _ = X6.matching_model(cnf, {})
        ans = True if model is not None else None
    elif arm == 'cdcl':
        import experiments.claude_v89_fast_cdcl as V89
        ans, model = V89.route(cnf, work)
    else:
        import experiments.claude_w34_freeze as W34
        ans, model = W34.route(cnf, work)
    if ans is None:
        print(json.dumps(dict(result='declined', cpu=round(time.process_time(), 3))), flush=True)
        return
    if ans is False:
        print(json.dumps(dict(result='wrong', cpu=round(time.process_time(), 3))), flush=True)
        return
    print(json.dumps(dict(stage='check', cpu=round(time.process_time(), 3))), flush=True)
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    first = None
    if not ok:
        val = lambda l: model.get(abs(l), False) == (l > 0)
        first = next(([i, list(c)] for i, c in enumerate(cnf) if not any(val(l) for l in c)), None)
    print(json.dumps(dict(result='certified' if ok else 'invalid', reason=why, first_falsified=first,
                          cpu=round(time.process_time(), 3))), flush=True)


def prepare(w24dir, wd):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w6_cold_union as W6
    import experiments.cnf_two_center_router as R
    from experiments.measure_cnf_one_bit_bounds import source_hash
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    srcs = []

    def add(group, name, text):
        sid = f'{len(srcs):05d}'
        (wd / 'src' / f'{sid}.cnf').write_bytes(text)
        srcs.append(dict(id=sid, group=group, name=name, sha256=hashlib.sha256(text).hexdigest()))
    for s in json.loads((Path(w24dir) / 'sources.json').read_text()):
        if s['truth'] is True:
            add('w24', s['aliases'][0]['name'], (Path(w24dir) / 'src' / f'{s["id"]}.cnf').read_bytes())
    want = {r['sha256']: r['name'] for r in json.loads(Path('experiments/results/w5-growing-family/classify.json').read_text())['rows']
            if r['truth'] is True}
    for g, p, n, raw, truth in V67.items():
        if truth is not True:
            continue
        h = source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))
        if h in want:
            add('w5_open', n, W6.dimacs([list(c) for c in raw]).encode())
            del want[h]
    rng = random.Random(5005)
    enc = dict(sinz=V62.wphp, totalizer=V62.wphp, bubble=V72.wphp)
    for e, gen in enc.items():
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                for sat in (False, True):
                    raw = gen(k, n, sat, e)
                    if len(raw) > 600_000:
                        continue
                    sh = [tuple(c) for c in raw]
                    rng.shuffle(sh)
                    if not sat:
                        continue
                    for pname, inp in (('original', [tuple(c) for c in raw]),
                                       ('renamed', V88.rename([tuple(c) for c in raw], f'w5:{e}:{k}:{n}:{sat}')),
                                       ('shuffled', sh)):
                        add('w5_near', f'{e}_{k}_{n}_{pname}', W6.dimacs([list(c) for c in inp]).encode())
    (wd / 'sources.json').write_text(json.dumps(srcs))
    print(json.dumps(dict(Counter(s['group'] for s in srcs)), indent=1), 'w5_open not found:', len(want))


def attempt(wd, src, arm):
    d = Path(wd) / 'models'
    d.mkdir(exist_ok=True)
    t0 = time.time()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x3_sat_structure', 'one', arm,
                         str(Path(wd) / 'src' / f'{src["id"]}.cnf'), str(d), f'{src["id"]}__{arm}'], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'result' in e), None)
    row = dict(id=src['id'], group=src['group'], name=src['name'], arm=arm, wall=round(time.time() - t0, 2))
    if fin:
        row.update(fin)
    else:
        st = [e for e in ev if 'stage' in e]
        row.update(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', stage=st[-1]['stage'] if st else 'start',
                   cpu=10.0, stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:])
    return row


def run(wd, jobs):
    import experiments.claude_u1_union as U
    import experiments.claude_w34_freeze as W34
    man = json.loads(W34.MANIFEST.read_text())
    for f, h in man['route_files'].items():
        assert U.file_hash(f) == h, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(wd) / 'sources.json').read_text())
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['id'], json.loads(l)['arm']) for l in log.open()} if log.exists() else set()
    todo = [(s, a) for s in srcs for a in ARMS if (s['id'], a) not in done]
    with ThreadPoolExecutor(jobs) as ex, log.open('a') as f:
        for row in ex.map(lambda t: attempt(wd, *t), todo):
            f.write(json.dumps(row) + '\n')
            f.flush()
    rows = [json.loads(l) for l in log.open()]
    by = {}
    for r in rows:
        by.setdefault(r['id'], {})[r['arm']] = r
    s = {}
    for g in ('w24', 'w5_open', 'w5_near', 'all'):
        ids = [i for i, a in by.items() if g == 'all' or next(iter(a.values()))['group'] == g]
        ok = lambda i, a: by[i].get(a, {}).get('result') == 'certified'
        s[g] = dict(n=len(ids), **{a: sum(ok(i, a) for i in ids) for a in ARMS},
                    structural_only=sum((ok(i, 'lift') or ok(i, 'match')) and not ok(i, 'cdcl') and not ok(i, 'dispatch') for i in ids),
                    union=sum(any(ok(i, a) for a in ARMS) for i in ids),
                    dispatch_loses_to_cdcl=sum(ok(i, 'cdcl') and not ok(i, 'dispatch') for i in ids),
                    cdcl_loses_to_dispatch=sum(ok(i, 'dispatch') and not ok(i, 'cdcl') for i in ids),
                    lift_declined=sum(by[i].get('lift', {}).get('result') == 'declined' for i in ids),
                    lift_invalid=sum(by[i].get('lift', {}).get('result') == 'invalid' for i in ids),
                    match_declined=sum(by[i].get('match', {}).get('result') == 'declined' for i in ids),
                    match_invalid=sum(by[i].get('match', {}).get('result') == 'invalid' for i in ids),
                    wrong=sum(r.get('result') == 'wrong' for i in ids for r in by[i].values()),
                    errors=sum(r.get('result') == 'error' for i in ids for r in by[i].values()))
    s['invalid_models'] = [dict(id=r['id'], arm=r['arm'], name=r['name'], first_falsified=r.get('first_falsified'))
                           for r in rows if r.get('result') == 'invalid']
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'prepare':
        prepare(sys.argv[2], sys.argv[3])
    else:
        run(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)
