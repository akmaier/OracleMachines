"""X227: v7k16 = v7k15 with the cheap specific routes first and a size-scaled adder recognition slice.

X225: v7k15 lost ripple_8_unsat_1 (the adder route's 1 s recognition slice did not finish; recognition alone takes 0.6-1.6 s
on X225's s = 7 / 8, t = 72 chains, measured here) and random3__165_12 (v67 out of time after probSAT-first and gates), and
ordering_110_drop_pred timed out because v7k14's family / hall gates (2.7 s on 2 M clauses) run before X209's direct
model.
v7k16's worker (one parse, as v7k15):
  1 ordering route (X225: fast_detect; oracle-cert-8 checked in process with v10's check)
  2 X204's direct drop_pred model (checked by verify_model)
  3 the adder route (X198 recognition, X150 certificate as X201 does) with recognition sliced at
    clamp(#clauses / 2,500, 1 s, 4 s), only if the source has unit clauses
  4 X220's worker (v7k14 + probSAT-first); the later layers' X204.direct and X198.recover_x198 calls return the results
    already computed (content memo), so nothing is done twice
Measured: v7k16 vs v7k15 on X225's 208 sources (10 s CPU, v8 replay, two replays for changed verdicts).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x227_v7k16 run X225WORK WORK
  python3 -m experiments.claude_x227_v7k16 one CNF TRUTH OUTDIR NAME   (v7k16 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X227.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x227-v7k16')
ARMS = {'v7k16': 'experiments.claude_x227_v7k16', 'v7k15': 'experiments.claude_x225_v7k15'}


def adder_slice(m):
    return min(4.0, max(1.0, m / 2500))


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import experiments.claude_x225_v7k15 as X225
    X225.install()
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x192_ordering_kind as X192
    import experiments.claude_x198_local_probing as X198
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x222_ordering_index as X222
    import verify_certificate as VC
    import verify_certificate_v10 as V10
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    fast = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else fast(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    out = Path(outdir)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)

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
    # 1 ordering
    t0 = time.process_time()
    d = X222.fast_detect([c for c in cnf if len(c) >= 2])
    say(attempt='ordering_detect10', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        (out / f'{name}.cnf').write_bytes(raw)
        cert = X192.cert_for(d[0], d[1], raw)
        (out / f'{name}.cert.json').write_text(json.dumps(cert))
        idx = {tuple(sorted(set(c))) for c in cnf}
        ok, why = (True, None) if () in idx else V10.check_ordering(idx, cert)
        if done('ordering10', ok, why, False, t0):
            return
    # 2 direct drop_pred model
    t0 = time.process_time()
    m = X204.direct(cnf)
    say(attempt='drop_pred_direct16', result='fired' if m else 'none', route_cpu=round(time.process_time() - t0, 3))
    if m is not None:
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in m.items() if b))))
        ok, why = VM.verify(p)
        if done('drop_pred_direct', ok, why, True, t0):
            return
    # 3 adder route with a size-scaled recognition slice
    rec = None
    if any(len(c) == 1 for c in cnf):
        t0 = time.process_time()
        sl = adder_slice(len(cnf))
        try:
            rec = V93.run_slice(lambda: X198.recover_x198(cnf), sl)
        except (V93.Slice, TimeoutError):
            rec = None
        say(attempt='adder16', result='recognized' if rec else 'none', slice=sl, route_cpu=round(time.process_time() - t0, 3))
        if rec:
            s_, t_, R, lit = rec
            verdict, cert, _ = X150.decide(s_, t_, R)
            x = lambda j, b: j * s_ + b + 1
            cv = lambda j: (t_ + 1) * s_ + j
            key = {x(j, b): ('x', j, b) for j in range(t_ + 1) for b in range(s_)} | {cv(j): ('c', j) for j in range(1, t_ + 1)}
            (out / f'{name}.cnf').write_bytes(raw)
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
            if done('adder', ok, why, verdict == 'SAT', t0):
                return
    # 4 the rest of v7k15's chain; the early decisions are not recomputed
    X204.direct = lambda c, _m=m: _m
    X198.recover_x198 = lambda c, *a, _r=rec, **kw: _r
    import experiments.claude_x220_probsat_first as X220
    X220.worker(cnf_path, truth, outdir, name)


def run(x225work, work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    src = [json.loads(l) for l in open('experiments/results/x225-heldout6/run.jsonl')]
    items = []
    for r in src:
        p = Path(x225work) / 'src' / f"{r['id']}.cnf"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
        items.append(dict(id=r['id'], family=r['family'], truth=r['truth'], path=str(p)))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def one_pair(it, k, tag):
        row = {}
        for a in (('v7k16', 'v7k15') if k % 2 == 0 else ('v7k15', 'v7k16')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}{tag}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}{tag}__{a}")
            r.pop('attempts', None)
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: dict(t[1], **one_pair(t[1], t[0], '')), enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k16') != ok(r, 'v7k15')]
    rep = {r['id']: [one_pair(r, k, f'_r{k}') for k in range(2)] for r in changed}
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'replay.json').write_text(json.dumps(rep, indent=1))
    stable = {}
    for r in changed:
        w = 'v7k16' if ok(r, 'v7k16') else 'v7k15'
        l_ = 'v7k15' if w == 'v7k16' else 'v7k16'
        stable[r['id']] = dict(first_winner=w, stable=all(x[w]['result'] == 'certified' and x[l_]['result'] != 'certified' for x in rep[r['id']]))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    x225 = {r['id']: r for r in src}
    s = dict(n=len(rows), certified={a: sum(ok(r, a) for r in rows) for a in ARMS},
             vs_v7j_on_panel=dict(v7k16_only_vs_v7j=sum(ok(r, 'v7k16') and x225[r['id']]['v7j']['result'] != 'certified' for r in rows),
                                  v7j_only_vs_v7k16=[r['id'] for r in rows if not ok(r, 'v7k16') and x225[r['id']]['v7j']['result'] == 'certified']),
             changed=stable, stable_gain=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k16'],
             stable_loss=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k15'],
             wrong=sum(ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows for a in ARMS),
             replay_failures=[(r['id'], a) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             over_9_5={a: sorted((r['id'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9.5) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
