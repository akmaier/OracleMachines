"""X189: route order for cheap CDCL wins: a 2 s CDCL slice in front of v7k6 (v7k6c), and where it can change a verdict.

AB8: complete_q5_11 (both), wphp_bubble_sat_4_64 and ordering_drop_pred_* are decided by plain V89 CDCL in 0.7-6.2 s
outside the clock, but v7k6 reaches CDCL only after its pigeon / sat-shape routes. AA11's pigeon predicate fires on 3,209
of the 3,500 W6 sources, so it cannot predict a decline; this run measures instead.
Stage 1 (probe): V89 CDCL in a 2 s CPU slice (V93) on every W6 source, one process each; status and CPU.
  Joined with X175's paired W6 run (v7k11 = v7k6 plus the class cache; per-source result and CPU) and AA11's predicates:
  a CDCL-first slice can only gain where v7k11 does not certify and the probe decides, and can only lose where the probe
  does not decide and v7k11 certifies above 10 - 2 - margin (taken as 7 s).
Stage 2 (paired): v7k6c vs v7k6 (X153) on every source in either set, two repetitions with arms alternating, 10 s CPU,
  artifacts re-verified (AA18.replay). Triggers compared on the stage-2 data:
    always       the CDCL slice on every source
    gated        the slice only where AA11's random gate (X125) does not fire and the source has <= 20,000 clauses
v7k6c's worker: raw V89 CDCL in a 2 s slice (model -> verify_model; refutation -> oracle-cert-1 RUP, verifier v1), then
X153's worker in the same process (CPU counts against the same 10 s).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x189_cdcl_first probe W6DIR
  python3 -m experiments.claude_x189_cdcl_first paired W6DIR WORK
  python3 -m experiments.claude_x189_cdcl_first one CNF TRUTH OUTDIR NAME     (v7k6c worker)
  python3 -m experiments.claude_x189_cdcl_first cdcl2 CNF                     (probe worker)
Written by Opus (Claude Opus 5.5) for todo.md task X189.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x189-cdcl-first')
SLICE = 2.0
EDGE = 7.0


def cdcl2(path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (8, 9))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t1 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), SLICE)
        st = r[0] if r else 'none'
    except (V93.Slice, TimeoutError):
        st = 'slice'
    print(json.dumps(dict(status=st, parse=round(t1 - t0, 3), cdcl=round(time.process_time() - t1, 3), clauses=len(cnf))))


def worker(cnf_path, truth, outdir, name):
    """v7k6c: raw V89 CDCL in a 2 s slice (no physical normalization: that alone costs ~1.7 s on 240k clauses); a model is
    written and checked by verify_model, a refutation written as oracle-cert-1 RUP and checked by verifier v1; anything
    else (slice, rejection) falls through to X153's worker in the same process."""
    import hashlib
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_certificate as VC
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), SLICE)
    except (V93.Slice, TimeoutError):
        r = None
    out = Path(outdir)
    if r and r[0] in ('SAT', 'UNSAT'):
        (out / f'{name}.cnf').write_bytes(raw)
        if r[0] == 'SAT':
            p = out / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in r[1].items() if b))))
            ok, why = VM.verify(p)
        else:
            (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in r[1]))
            p = out / f'{name}.cert.json'
            p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
            ok, why = VC.verify(p)
        ans = r[0] == 'SAT'
        wrong = truth in ('True', 'False') and (truth == 'True') != ans
        res = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='cdcl_first', result=res, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if res in ('certified', 'wrong'):
            say(final=res, route='cdcl_first', answer=ans, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    else:
        say(attempt='cdcl_first', result='slice', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def probe(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = json.loads((Path(w6) / 'sources.json').read_text())

    def go(s):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x189_cdcl_first', 'cdcl2', str(Path(w6) / 'src' / f"{s['id']}.cnf")],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(id=s['id'], **(ev[-1] if ev else dict(status='error', rc=pr.returncode)))
    with ThreadPoolExecutor(4) as ex, (OUT / 'probe.jsonl').open('w') as f:
        for r in ex.map(go, srcs):
            f.write(json.dumps(r) + '\n')
            f.flush()
    sets()


def sets():
    probe = {r['id']: r for r in map(json.loads, (OUT / 'probe.jsonl').open())}
    x175 = {r['id']: r for r in map(json.loads, open('experiments/results/x175-v7k11/w6/run.jsonl'))}
    aa11 = {r['id']: r for r in map(json.loads, open('experiments/results/aa11-partition/run.jsonl'))}
    dec = lambda i: probe[i]['status'] in ('SAT', 'UNSAT')
    cert = lambda i: x175[i]['v7k11']['result'] == 'certified'
    gain = sorted(i for i in probe if not cert(i) and dec(i))
    risk = sorted(i for i in probe if cert(i) and not dec(i) and x175[i]['v7k11']['cpu'] > EDGE)
    s = dict(n=len(probe), probe=dict(Counter(r['status'] for r in probe.values())),
             decided_cpu_max=max(r['cdcl'] for r in probe.values() if dec(r['id'])),
             v7k11_uncertified=sum(not cert(i) for i in probe),
             gain_candidates=[(i, x175[i]['name'], probe[i]['status'], probe[i]['cdcl']) for i in gain],
             risk=len(risk), risk_random_gate=sum(aa11[i]['random'] for i in risk),
             risk_names=Counter(x175[i]['name'].rsplit('_', 2)[0] for i in risk).most_common(15))
    (OUT / 'sets.json').write_text(json.dumps(dict(s, gain_ids=gain, risk_ids=risk), indent=1))
    print(json.dumps(s, indent=1))


def paired(w6, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    st = json.loads((OUT / 'sets.json').read_text())
    ids = st['gain_ids'] + st['risk_ids']
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    arms = {'v7k6c': 'experiments.claude_x189_cdcl_first', 'v7k6': 'experiments.claude_x153_v7k6_portfolio'}
    truth = {s['id']: s.get('truth') for s in json.loads((Path(w6) / 'sources.json').read_text())}

    def pair(t):
        k, i = t
        p = Path(w6) / 'src' / f'{i}.cnf'
        row = dict(id=i, set='gain' if i in st['gain_ids'] else 'risk', truth=truth[i])
        for rep in range(2):
            for a in (('v7k6c', 'v7k6') if (k + rep) % 2 == 0 else ('v7k6', 'v7k6c')):
                r = V7J.call_full(arms[a], p, 'None', certs, f'{i}_{rep}__{a}')
                if r['result'] == 'certified':
                    r['replay'] = AA18.replay(certs, f'{i}_{rep}__{a}')
                r.pop('attempts', None)
                row[f'{a}_{rep}'] = r
        return row
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'paired.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(ids)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    ok = lambda r, a: all(r[f'{a}_{k}']['result'] == 'certified' for k in range(2))
    any_ok = lambda r, a: any(r[f'{a}_{k}']['result'] == 'certified' for k in range(2))
    ans = lambda r, a, k: {'model': True, 'cert': False}.get(str(r[f'{a}_{k}'].get('replay', '')).split(':')[0])
    s = dict(n=len(rows),
             stable_gain=[i['id'] for i in rows if ok(i, 'v7k6c') and not any_ok(i, 'v7k6')],
             stable_loss=[i['id'] for i in rows if ok(i, 'v7k6') and not any_ok(i, 'v7k6c')],
             unstable=[i['id'] for i in rows if not (ok(i, 'v7k6c') or not any_ok(i, 'v7k6c')) or not (ok(i, 'v7k6') or not any_ok(i, 'v7k6'))],
             wrong=sum(1 for r in rows for a in ('v7k6c', 'v7k6') for k in range(2)
                       if r[f'{a}_{k}']['result'] == 'certified' and r['truth'] is not None and ans(r, a, k) is not None and ans(r, a, k) != r['truth']),
             replay_failures=[(r['id'], a, k) for r in rows for a in ('v7k6c', 'v7k6') for k in range(2)
                              if r[f'{a}_{k}']['result'] == 'certified' and not str(r[f'{a}_{k}'].get('replay', '')).endswith('ok')],
             by_set={x: dict(n=sum(r['set'] == x for r in rows), v7k6c=sum(ok(r, 'v7k6c') for r in rows if r['set'] == x),
                             v7k6=sum(ok(r, 'v7k6') for r in rows if r['set'] == x)) for x in ('gain', 'risk')})
    (OUT / 'paired.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'probe':
        probe(sys.argv[2])
    elif cmd == 'sets':
        sets()
    elif cmd == 'paired':
        paired(sys.argv[2], sys.argv[3])
    elif cmd == 'cdcl2':
        cdcl2(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
