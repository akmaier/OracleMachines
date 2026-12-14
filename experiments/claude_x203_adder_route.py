"""X203: carry-select adder chains at s >= 7, and an adder route built from the blind recovery.

X195: csel_7_unsat_0 / 1 (s = 7, t = 24, X154-renamed) are uncertified by v7k11taf and v7j; ripple and CLA at s = 7
are certified. v7k11taf has no adder route: every adder chain is certified by the generic v67 route (X195: ripple / CLA
s = 7 in 1.5-2.5 s of v67), and on csel s = 7 v67 runs out of its 4.5 s slice (UNSAT: then nothing; SAT: probSAT /
CDCL after it).
Adder route (this module; X150 / X184 / X190 / X198 unchanged):
  recognition  X198.recover_x198 (X190's end-set candidates over X184's probing, FastProp): (s, t, R) and a literal map
  UNSAT        X150.decide(s, t, R) lemma lines (x variables only, template numbering) mapped through the recovered
               literals, written as an oracle-cert-1 'rup' certificate and checked by verifier v1 (verify_certificate)
  SAT          X150's model mapped through the recovered literals, extended by unit propagation, written as
               oracle-model-1 and checked by verify_model
Measured on ripple / CLA / carry-select chains, s = 5, 6, 7, 8, t = 8, 24, 64, UNSAT and SAT (X150's R: reachable set
plus three seeded extras; SAT: minus one reachable value), X154-renamed (seeds 'x203:...'), plus X195's two residuals:
  route        recognition / construction / check CPU, certified or the stage that fails (each stage in a 10 s slice)
  policy       v7k11taf (X195's worker) in its own process, 10 s CPU: result, route, CPU, the v67 attempt's outcome
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x203_adder_route run X195WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task X203.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x203-adder-route')


def route(cnf, raw, d, name):
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x150_adder_route as X150
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x198_local_probing as X198
    sys.path.insert(0, 'verifier')
    import verify_certificate as VC
    import verify_model as VM
    out = dict()

    def sl(fn):
        t0 = time.process_time()
        try:
            r = V93.run_slice(fn, 10.0)
            st = 'ok'
        except (V93.Slice, TimeoutError):
            r, st = None, 'budget'
        return r, st, round(time.process_time() - t0, 3)
    rec, st, c = sl(lambda: X198.recover_x198(cnf))
    out.update(recognition=st if rec is not None or st == 'budget' else 'declined', recognition_cpu=c)
    if rec is None:
        return out
    s, t, R, lit = rec
    out['params'] = [s, t, len(R)]
    res, st, c = sl(lambda: X150.decide(s, t, R))
    out.update(construction=st, construction_cpu=c)
    if res is None:
        return out
    verdict, cert, _ = res
    x = lambda j, b: j * s + b + 1
    cv = lambda j: (t + 1) * s + j
    key = {x(j, b): ('x', j, b) for j in range(t + 1) for b in range(s)} | {cv(j): ('c', j) for j in range(1, t + 1)}
    h = hashlib.sha256(raw).hexdigest()
    (d / f'{name}.cnf').write_bytes(raw)
    t0 = time.process_time()
    if verdict == 'SAT':
        A = {}
        for v, b in cert.items():
            if v in key and key[v] in lit:
                L = lit[key[v]]
                A[abs(L)] = b == (L > 0)
        val = X162.Prop([tuple(cl) for cl in cnf]).run(A) or {}
        p = d / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in val.items() if b))))
        ok, why = VM.verify(p)
    else:
        lines = [[lit[key[abs(l)]] * (1 if l > 0 else -1) for l in ln] for ln in cert]
        (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
        p = d / f'{name}.cert.json'
        p.write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', proof=f'{name}.rup', cnf_sha256=h)))
        ok, why = VC.verify(p)
        out['lines'] = len(lines)
    out.update(verdict=verdict, checked=bool(ok), reason=why, check_cpu=round(time.process_time() - t0, 3),
               total_cpu=round(out['recognition_cpu'] + out['construction_cpu'] + time.process_time() - t0, 3))
    return out


def instances(d):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_x154_blind_adder as X154
    import experiments.claude_x162_other_adders as X162
    import experiments.claude_x172_transcript_kind as K
    items = []
    for s in (5, 6, 7, 8):
        for t in (8, 24, 64):
            St = sorted({(j % 2 ** s) for j in range(t, 2 * t + 1)}) if t + 1 < 2 ** s else list(range(2 ** s))
            rng = random.Random(f'x150:{s}:{t}')
            extra = rng.sample([v for v in range(2 ** s) if v not in St], min(3, 2 ** s - len(St)))
            Ru = sorted(set(St) | set(extra))
            Rs = sorted(set(Ru) - {St[rng.randrange(len(St))]})
            for kind in ('ripple', 'cla', 'csel'):
                for tag, R in (('unsat', Ru), ('sat', Rs)):
                    orig = AA5.adder_build(s, t, R)[0] if kind == 'ripple' else X162.build(kind, s, t, R)[0]
                    cnf = X154.rename(orig, f'x203:{kind}:{s}:{t}:{tag}')
                    p = d / f'{kind}_{s}_{t}_{tag}.cnf'
                    p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
                    items.append(dict(id=p.stem, kind=kind, s=s, t=t, truth=tag == 'sat', path=str(p)))
    return items


def run(x195work, work):
    import experiments.claude_x125_policy_v7i as V7J
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'route').mkdir(exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    items = instances(work / 'src')
    x195 = {r['id']: r for r in map(json.loads, open('experiments/results/x195-heldout2/run.jsonl'))}
    for i in range(2):
        sid = f'adder_chain__csel_7_unsat_{i}'
        p = Path(x195work) / 'src' / f'{sid}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x195[sid]['sha256']
        items.append(dict(id=f'x195_{sid}', kind='csel', s=7, t=24, truth=False, path=str(p)))
    for it in items:
        raw = Path(it['path']).read_bytes()
        it['sha256'] = hashlib.sha256(raw).hexdigest()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        it['clauses'] = len(cnf)
        it['route'] = route(cnf, raw, work / 'route', it['id'])
        print(json.dumps(dict(id=it['id'], route=it['route'])), flush=True)

    def pol(it):
        r = V7J.call_full('experiments.claude_x195_heldout2', Path(it['path']), 'None', work / 'certs', it['id'])
        r['v67'] = next(((a[1], a[2]) for a in r['attempts'] if a[0] == 'v67'), None)
        r.pop('attempts')
        return dict(it, policy=r)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pol, items))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok_r = lambda r: r['route'].get('checked') and (r['route']['verdict'] == 'SAT') == r['truth']
    ok_p = lambda r: r['policy']['result'] == 'certified'
    cells = {}
    for r in rows:
        c = cells.setdefault(f"{r['kind']}/s={r['s']}", dict(n=0, route=0, policy=0, route_cpu_max=0.0, policy_cpu_max=0.0, route_only=[], policy_only=[]))
        c['n'] += 1
        c['route'] += bool(ok_r(r))
        c['policy'] += ok_p(r)
        if ok_r(r):
            c['route_cpu_max'] = max(c['route_cpu_max'], r['route']['total_cpu'])
        if ok_p(r):
            c['policy_cpu_max'] = max(c['policy_cpu_max'], r['policy']['cpu'])
        if ok_r(r) and not ok_p(r):
            c['route_only'].append(r['id'])
        if ok_p(r) and not ok_r(r):
            c['policy_only'].append(r['id'])
    s = dict(n=len(rows), route=sum(bool(ok_r(r)) for r in rows), policy=sum(ok_p(r) for r in rows),
             route_wrong=sum(bool(r['route'].get('checked')) and (r['route']['verdict'] == 'SAT') != r['truth'] for r in rows),
             route_failures={r['id']: {k: r['route'].get(k) for k in ('recognition', 'construction', 'checked', 'reason')} for r in rows if not ok_r(r)},
             cells=cells)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    run(sys.argv[2], sys.argv[3])
