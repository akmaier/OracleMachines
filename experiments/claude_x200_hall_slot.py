"""X200: a 5 s adaptive-probSAT slot gated by X151's matching recognizer (v7k6h), in front of v7k6.

X197: on a = 400 rate-0.5 shaped-Hall SAT a 2 s probSAT run succeeds 42 / 180, a 5 s run 105 / 180; restarts hurt.
X151.recognize accepts a CNF only if it is a bipartite matching structure with |left| = |right| plus noise clauses over
matching variables (so the deficit-1 UNSAT shaped-Hall instances, |left| = |right| + 1, are declined).
v7k6h's worker: X151.recognize on the parsed CNF; if it accepts, X160's adaptive wprobsat (all weights 1) in a 5 s CPU
slice (seed 'x200:<sha256>'); a model is written as oracle-model-1 and checked by verify_model; otherwise (gate declines,
or no model) X153's v7k6 worker in the same process (one 10 s clock).
Measured:
  gate      X151.recognize's CPU (with the parse) on all 3,500 W6 sources and where it fires
  paired    v7k6h vs v7k6 on X188's and X195's shaped-Hall sources (SAT and UNSAT; bytes from their work directories,
            hashes checked) and on every W6 source where the gate fires; two repetitions, arms alternating, 10 s CPU,
            artifacts replayed (AA18.replay)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x200_hall_slot run W6DIR X188WORK X195WORK WORK
  python3 -m experiments.claude_x200_hall_slot one CNF TRUTH OUTDIR NAME   (v7k6h worker)
Written by Opus (Claude Opus 5.5) for todo.md task X200.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x200-hall-slot')
SLOT = 5.0
ARMS = {'v7k6h': 'experiments.claude_x200_hall_slot', 'v7k6': 'experiments.claude_x153_v7k6_portfolio'}


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x151_matching_search as X151
    import experiments.claude_x160_weighted_probsat as X160
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    try:
        rec = X151.recognize(cnf)
    except Exception:
        rec = None
    say(attempt='hall_gate', result='fired' if rec else 'none', route_cpu=round(time.process_time() - t0, 3))
    if rec:
        t0 = time.process_time()
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'x200:{h}'), t0 + SLOT, True)
        if model is not None:
            out = Path(outdir)
            (out / f'{name}.cnf').write_bytes(raw)
            p = out / f'{name}.model.json'
            p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b))))
            ok, why = VM.verify(p)
            wrong = truth == 'False'
            r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
            say(attempt='hall_probsat', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
            if r in ('certified', 'wrong'):
                say(final=r, route='hall_probsat', answer=True, sha256=h)
                return
        else:
            say(attempt='hall_probsat', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def run(w6, x188work, x195work, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x151_matching_search as X151
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    gate = []
    fired = []
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    for s in srcs:
        p = Path(w6) / 'src' / f"{s['id']}.cnf"
        t0 = time.process_time()
        cnf = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
        t1 = time.process_time()
        try:
            r = X151.recognize(cnf)
        except Exception:
            r = None
        t2 = time.process_time()
        gate.append((round(t2 - t1, 3), round(t2 - t0, 3), s['aliases'][0]['name']))
        if r:
            fired.append(dict(id=f"w6_{s['id']}", name=s['aliases'][0]['name'], truth=s.get('truth'), path=str(p)))
    items = list(fired)
    for tag, wd, res in (('x188', x188work, 'experiments/results/x188-heldout/run.jsonl'), ('x195', x195work, 'experiments/results/x195-heldout2/run.jsonl')):
        for r in map(json.loads, open(res)):
            if r['family'] == 'shaped_hall':
                p = Path(wd) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(id=f"{tag}_{r['id']}", name=r['id'], truth=r['truth'], path=str(p)))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def pair(t):
        k, it = t
        row = dict(it)
        for rep in range(2):
            for a in (('v7k6h', 'v7k6') if (k + rep) % 2 == 0 else ('v7k6', 'v7k6h')):
                r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}_{rep}__{a}")
                if r['result'] == 'certified':
                    r['replay'] = AA18.replay(certs, f"{it['id']}_{rep}__{a}")
                r['gate'] = next((x[1] for x in r.get('attempts', []) if x[0] == 'hall_gate'), None)
                r.pop('attempts', None)
                row[f'{a}_{rep}'] = r
        return row
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(items)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    ok = lambda r, a: all(r[f'{a}_{k}']['result'] == 'certified' for k in range(2))
    anyok = lambda r, a: any(r[f'{a}_{k}']['result'] == 'certified' for k in range(2))
    ans = lambda r, a, k: {'model': True, 'cert': False}.get(str(r[f'{a}_{k}'].get('replay', '')).split(':')[0])
    grp = lambda pre: [r for r in rows if r['id'].startswith(pre)]
    s = dict(gate=dict(w6_fired=len(fired), w6_fired_names=[x['name'] for x in fired], recognize_cpu_total=round(sum(g[0] for g in gate), 1),
                       recognize_cpu_top=sorted(gate, reverse=True)[:6]),
             n=len(rows),
             by_group={pre: dict(n=len(grp(pre)), v7k6h_stable=sum(ok(r, 'v7k6h') for r in grp(pre)), v7k6_stable=sum(ok(r, 'v7k6') for r in grp(pre)),
                                 v7k6h_any=sum(anyok(r, 'v7k6h') for r in grp(pre)), v7k6_any=sum(anyok(r, 'v7k6') for r in grp(pre)))
                       for pre in ('w6_', 'x188_', 'x195_')},
             stable_gain=[r['id'] for r in rows if ok(r, 'v7k6h') and not anyok(r, 'v7k6')],
             stable_loss=[r['id'] for r in rows if ok(r, 'v7k6') and not anyok(r, 'v7k6h')],
             unstable=[r['id'] for r in rows if anyok(r, 'v7k6h') != ok(r, 'v7k6h') or anyok(r, 'v7k6') != ok(r, 'v7k6')],
             wrong=sum(1 for r in rows for a in ARMS for k in range(2)
                       if r[f'{a}_{k}']['result'] == 'certified' and r['truth'] is not None and ans(r, a, k) is not None and ans(r, a, k) != r['truth']),
             replay_failures=[(r['id'], a, k) for r in rows for a in ARMS for k in range(2)
                              if r[f'{a}_{k}']['result'] == 'certified' and not str(r[f'{a}_{k}'].get('replay', '')).endswith('ok')],
             gate_fired_unsat=[r['id'] for r in rows if r['truth'] is False and r['v7k6h_0'].get('gate') == 'fired'],
             max_cpu={a: max([r[f'{a}_{k}']['cpu'] for r in rows for k in range(2) if r[f'{a}_{k}']['result'] == 'certified'] or [0]) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
