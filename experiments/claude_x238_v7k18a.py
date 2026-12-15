"""X238: v7k18a = v7k17 with verifier v11's adder-chain certificates in the adder route and a recognition slice that
uses the clock.

X234: v11's 'adder_chain' check is <= 3 s up to t = 200 (X150's RUP check 24-96 s); 77 / 84 UNSAT configurations of
X229's grid fit the 10 s clock with it (RUP 27). X229: the route's 4 s recognition cap loses 9 SAT configurations
that fit.
v7k18a's adder step (otherwise v7k17 = X237's worker, unchanged):
  slice      min(max(1 s, clauses / 2,000), 9 s - CPU used); only if the source has unit clauses (as before)
  decide     X198's recognition (s, t, R, lit); AA5.direct's reachable sets decide SAT / UNSAT
  UNSAT      X234.build_cert -> oracle-cert-11 adder_chain, checked in process by verify_certificate_v11.verify_read
             (route 'adder11'); on a rejection X150's RUP certificate as before (route 'adder')
  SAT        X150.decide's model, extended by X162's propagation, checked by verify_model (route 'adder')
Measured against v7k17 (10 s CPU, replay with verify_certificate_v11, which delegates other formats to v10 / v9 / v8):
  panels   the 72 adder_chain sources of X225 / X228 / X237 (bytes hash-checked), one paired run, two more for changes
  grid     X229's 168 configurations (written from X229.build; hashes as X229's run.jsonl), one paired run, two more
           for changes
  W6       all 3,500 sources: experiments/claude_x238_w6.py
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x238_v7k18a run WORK x225-heldout6=DIR x228-heldout7=DIR x237-heldout8=DIR
  python3 -m experiments.claude_x238_v7k18a one CNF TRUTH OUTDIR NAME   (v7k18a worker)
Written by Opus (Claude Opus 5.5) for todo.md task X238.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x238-v7k18a')
ARMS = {'v7k18a': 'experiments.claude_x238_v7k18a', 'v7k17': 'experiments.claude_x237_v7k17'}
V11 = 'verifier/verify_certificate_v11.py'


def adder_slice(m):
    return min(max(1.0, m / 2000), 9.0 - time.process_time())


def adder_step(cnf, raw, h, out, name, truth, say):
    """Returns True when it emitted a final verdict; otherwise the caller continues with the rest of the chain."""
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x234_chain_cert as X234
    import verify_certificate as VC
    import verify_certificate_v11 as V11m
    import verify_model as VM

    def done(route, ok, why, ans, t0):
        wrong = truth in ('True', 'False') and (truth == 'True') != ans
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt=route, result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route=route, answer=ans, sha256=h)
            return True
        for q in out.glob(f'{name}.*'):
            q.unlink()
        return False
    t0 = time.process_time()
    sl = adder_slice(len(cnf))
    if sl < 0.5:
        return False, None
    try:
        rec = V93.run_slice(lambda: X198.recover_x198(cnf), sl)
    except (V93.Slice, TimeoutError):
        rec = None
    say(attempt='adder18', result='recognized' if rec else 'none', slice=round(sl, 3), route_cpu=round(time.process_time() - t0, 3))
    if not rec:
        return False, rec
    s_, t_, R, lit = rec
    S = AA5.direct('adder', s_, t_, R)[3]
    (out / f'{name}.cnf').write_bytes(raw)
    if S[-1] <= set(R):
        cert = X234.build_cert(cnf, rec, h)
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(cert))
        ok, why = V11m.verify_read(raw, cert)
        if done('adder11', ok, why, False, t0):
            return True, rec
        (out / f'{name}.cnf').write_bytes(raw)
    verdict, cert, _ = X150.decide(s_, t_, R)
    x = lambda j, b: j * s_ + b + 1
    cv = lambda j: (t_ + 1) * s_ + j
    key = {x(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cv(j): ('c', j) for j in range(1, t_ + 1)}
    if verdict == 'SAT':
        A = {}
        for v, b in cert.items():
            if v in key and key[v] in lit:
                L = lit[key[v]]
                A[abs(L)] = b == (L > 0)
        val = X162.Prop(cnf).run(A) or {}
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in val.items() if b))))
        ok, why = VM.verify(p)
    else:
        lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
        ok, why = VC.verify(p)
    return done('adder', ok, why, verdict == 'SAT', t0), rec


def worker(cnf_path, truth, outdir, name):
    """v7k17's worker with X227's adder step replaced by adder_step: X227.worker's own adder step is skipped by handing it
    a recognition that returns the result already computed here (None when this step declined or failed)."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import experiments.claude_x212_tight_gate as X212
    import experiments.claude_x236_hall_csp_route as X236
    X236.PROBSAT_FULL[0] = True
    X212.worker = X236.hall_worker
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x222_ordering_index as X222
    import experiments.claude_x227_v7k16 as X227
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    fast = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else fast(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    # ordering and drop_pred first, exactly as X227 does, but run here so that the adder step can follow them
    inner = X222.fast_detect
    seen = []
    X222.fast_detect = lambda c: seen.append(inner(c)) or seen[-1]
    V95.detect = lambda c: seen[0] if seen else None
    d = X222.fast_detect([c for c in cnf if len(c) >= 2])
    dp = X204.direct(cnf) if not d else None
    X222.fast_detect = lambda c, _d=d: _d
    X204.direct = lambda c, _m=dp: _m
    rec = None
    if not d and dp is None and any(len(c) == 1 for c in cnf):
        fin, rec = adder_step(cnf, raw, h, out, name, truth, say)
        if fin:
            return
    X198.recover_x198 = lambda c, *a, _r=rec, **kw: _r
    X227.adder_slice = lambda m: 0.001
    X227.worker(cnf_path, truth, outdir, name)


def run(work, *pairs):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_x229_adder_bound as X229
    OUT.mkdir(parents=True, exist_ok=True)
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    items = []
    for res, dd in (x.split('=') for x in pairs):
        for r in map(json.loads, open(f'experiments/results/{res}/run.jsonl')):
            if r['family'] == 'adder_chain':
                p = Path(dd) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(set=res.split('-')[0], id=r['id'], truth=r['truth'], path=str(p)))
    gdir = Path(work) / 'grid'
    gdir.mkdir(parents=True, exist_ok=True)
    for r in map(json.loads, open('experiments/results/x229-adder-bound/run.jsonl')):
        cnf0 = X229.build(r['kind'], r['s'], r['t'], r['tag'], r['form'])
        nv = max(abs(l) for c in cnf0 for l in c)
        raw = (f'p cnf {nv} {len(cnf0)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf0)).encode()
        assert hashlib.sha256(raw).hexdigest() == r['sha256']
        nm = f"{r['kind']}_{r['s']}_{r['t']}_{r['tag']}_{r['form']}"
        (gdir / f'{nm}.cnf').write_bytes(raw)
        items.append(dict(set='grid', id=nm, truth=r['tag'] == 'sat', path=str(gdir / f'{nm}.cnf')))

    def one_pair(it, k, tag):
        row = dict(set=it['set'], id=it['id'], truth=it['truth'], run=tag)
        for a in (('v7k18a', 'v7k17') if k % 2 == 0 else ('v7k17', 'v7k18a')):
            nm = f"{it['set']}_{it['id']}{tag}__{a}"
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier=V11)
            r.pop('attempts', None)
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: one_pair(t[1], t[0], ''), enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k18a') != ok(r, 'v7k17')]
    byid = {(it['set'], it['id']): it for it in items}
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [(byid[(r['set'], r['id'])], k, f'_r{k}') for r in changed for k in range(2)]))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    stable = {}
    for r in changed:
        w = 'v7k18a' if ok(r, 'v7k18a') else 'v7k17'
        l_ = 'v7k17' if w == 'v7k18a' else 'v7k18a'
        reps = [x for x in rep if (x['set'], x['id']) == (r['set'], r['id'])]
        stable[f"{r['set']}:{r['id']}"] = dict(first=w, stable=all(ok(x, w) and not ok(x, l_) for x in reps))
    sets = sorted({it['set'] for it in items})
    s = dict(items=len(items), certified={st: {a: sum(ok(r, a) for r in rows if r['set'] == st) for a in ARMS} for st in sets},
             stable_gains=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k18a'),
             stable_losses=sorted(k for k, v in stable.items() if v['stable'] and v['first'] == 'v7k17'),
             unstable=sorted(k for k, v in stable.items() if not v['stable']),
             routes_v7k18a={rt: sum(1 for r in rows if ok(r, 'v7k18a') and r['v7k18a']['route'] == rt) for rt in ('adder11', 'adder')},
             wrong=sum(ok(r, a) and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows + rep for a in ARMS),
             replay_failures=[(r['set'], r['id'], r['run'], a, r[a]['replay']) for r in rows + rep for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sorted((r['set'], r['id'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], *sys.argv[3:])
    else:
        worker(*sys.argv[2:6])
