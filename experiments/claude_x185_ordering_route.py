"""X185: an ordering-principle route in front of v7k6 (v7k6o).

AB8: W6's ordering_40 / _60 (and renamed) time out under every policy and resist V89 CDCL for 120 s. V95 already has the
route: sign-agnostic detection of the ordering principle (n variable-disjoint 'predecessor' clauses of width n - 1, every
literal's antisymmetry partner) and the O(n^2)-line RUP refutation B_m(i) for m = n .. 2. Directly on W6's sources it
detects in <= 0.02 s, emits 781 / 1,771 lines and V18 accepts them in 1.4 / 7.8 s; the policy never reaches it because
the pigeon routes run first.
v7k6o: detection first (bytes are parsed once; detection is linear in the input); if it fires, the proof is written as an
oracle-cert-1 'rup' certificate and verified by verifier v6 (v4's acceptance, faster RUP check); otherwise, or on a
failed check, v7k6 (X153) runs unchanged on the remaining clock.
Inputs: fresh orderings n = 20, 30, 40, 50, 60, 70, 80 (V43's generator) and their signed renamings (V88.rename, seeds
'x185:<n>'); SAT controls: one predecessor clause dropped (element 0 may be minimal) and one transitivity clause dropped;
W6's ordering family (02994-03000); and every other W6 source on which detection fires (all of W6 scanned, detection CPU
recorded). Paired with v7k6, 10 s per arm, every artifact checked by the standalone verifiers.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x185_ordering_route run W6DIR WORK
  python3 -m experiments.claude_x185_ordering_route one CNF TRUTH OUTDIR NAME   (v7k6o worker)
Written by Opus (Claude Opus 5.5) for todo.md task X185.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x185-ordering-route')


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v95_ordering_proofs as V95
    import verify_certificate_v6 as V6
    import verify_model as VM
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    d = V95.detect(cnf)
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    say(attempt='ordering_detect', result='fired' if d else 'none', route_cpu=round(time.process_time() - t0, 3))
    if d:
        lines = V95.proof(*d)
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        (out / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
        p = out / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
        ok, why = V6.verify(p)
        wrong = truth == 'True'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='ordering', result=r, reason=why, lines=len(lines), route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='ordering', answer=False, sha256=h)
            return
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def fresh(work):
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w6_cold_union as W6
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for n in (20, 30, 40, 50, 60, 70, 80):
        raw = [tuple(c) for c in V43.ordering(n)]
        trans = [i for i, c in enumerate(raw) if len(c) == 3]
        drop_t = raw[:trans[len(trans) // 2]] + raw[trans[len(trans) // 2] + 1:]
        for tag, cnf, truth in (('plain', raw, False), ('renamed', V88.rename(raw, f'x185:{n}'), False),
                                ('drop_pred', raw[:-n] + raw[-n + 1:], True), ('drop_trans', drop_t, None)):
            p = d / f'ord_{n}_{tag}.cnf'
            p.write_text(W6.dimacs([list(c) for c in cnf]))
            items.append(dict(id=p.stem, n=n, tag=tag, truth=truth, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    return items


def recheck(work, name):
    c, m = Path(work) / f'{name}.cert.json', Path(work) / f'{name}.model.json'
    if c.exists():
        pr = subprocess.run([sys.executable, 'verifier/verify_certificate_v7.py', str(c)], capture_output=True, text=True)
        return ('UNSAT', pr.returncode == 0)
    if m.exists():
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, w = VM.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(m)])
        return ('SAT', pr.returncode == 0)
    return None


def run(w6, work):
    import experiments.claude_v95_ordering_proofs as V95
    import experiments.claude_x125_policy_v7i as V7J
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    items = fresh(work)
    det_cpu, det_max, w6hits = 0.0, 0.0, []
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        t = time.process_time()
        d = V95.detect(cnf)
        dt = time.process_time() - t
        det_cpu += dt
        det_max = max(det_max, dt)
        name = s['aliases'][0]['name']
        if d or name.startswith('ordering'):
            w6hits.append(dict(id=f"w6_{s['id']}", n=None, tag=name, truth=s.get('truth'), path=str(Path(w6) / 'src' / f"{s['id']}.cnf"), detected=bool(d)))
    items += w6hits
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)

    def pair(t_):
        i, it = t_
        res = {}
        for a in (('v7k6o', 'v7k6') if i % 2 == 0 else ('v7k6', 'v7k6o')):
            mod = 'experiments.claude_x185_ordering_route' if a == 'v7k6o' else 'experiments.claude_x153_v7k6_portfolio'
            r = V7J.call_full(mod, Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            r['artifact'] = recheck(certs, f"{it['id']}__{a}") if r['result'] == 'certified' else None
            res[a] = r
        return dict(it, **res)
    rows = []
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            print(json.dumps(dict(id=r['id'], truth=r['truth'], v7k6o=(r['v7k6o']['result'], r['v7k6o']['route'], r['v7k6o']['cpu'], r['v7k6o']['artifact']),
                                  v7k6=(r['v7k6']['result'], r['v7k6']['route'], r['v7k6']['cpu'], r['v7k6']['artifact']))), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    wrong = lambda r, a: ok(r, a) and r[a]['artifact'] and r['truth'] is not None and (r[a]['artifact'][0] == 'SAT') != bool(r['truth'])
    s = dict(w6_detection=dict(sources=3500, fired=sum(h['detected'] for h in w6hits), fired_ids=[h['tag'] for h in w6hits if h['detected']],
                               cpu_total=round(det_cpu, 1), cpu_max=round(det_max, 3)),
             n=len(rows), v7k6o=sum(ok(r, 'v7k6o') for r in rows), v7k6=sum(ok(r, 'v7k6') for r in rows),
             v7k6o_only=[r['id'] for r in rows if ok(r, 'v7k6o') and not ok(r, 'v7k6')], v7k6_only=[r['id'] for r in rows if ok(r, 'v7k6') and not ok(r, 'v7k6o')],
             ordering_route=[(r['id'], r['v7k6o']['cpu']) for r in rows if r['v7k6o']['route'] == 'ordering'],
             wrong={a: sum(bool(wrong(r, a)) for r in rows) for a in ('v7k6o', 'v7k6')},
             artifact_failures=[(r['id'], a) for r in rows for a in ('v7k6o', 'v7k6') if ok(r, a) and not (r[a]['artifact'] and r[a]['artifact'][1])])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        worker(*sys.argv[2:6])
