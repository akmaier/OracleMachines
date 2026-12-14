"""X212: a tighter shaped-Hall gate for a 5 s adaptive-probSAT slot (v7k13h), in front of v7k13.

X200: X151's recognizer fires on 142 W6 sources (linear systems, Tseitin, small random formulas), so a gated 5 s slot
gained 9 shaped-Hall / drop_pred sources but lost 4 planted linear systems.
Tight gate: X151.recognize accepts, and the matching has >= 100 left vertices, and no XOR gadget (v7j's xor_triples),
and #noise clauses <= #edge variables. Offline on X200's 142 X151-firing W6 sources (this module's `sizing`, also run
before the paired run): it fires on 24, all of W6's shaped-Hall sat_100 / 200 / 400 at rates 0.25-2 (rate 4 has more noise
than edges); since the tight gate implies X151's, it fires on no other W6 source.
v7k13h's worker: the tight gate on the parsed CNF (the parse is handed on); if it fires, X160's adaptive wprobsat in a
5 s slice (seed 'x212:<sha256>'), the model checked by verify_model; otherwise or with no model, X209's v7k13 worker.
Paired: v7k13h vs v7k13 on the 24 W6 sources and on X188's, X195's and X202's shaped-Hall sources (hashes checked),
two repetitions, arms alternating, 10 s CPU, artifacts replayed by X207's v8 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x212_tight_gate run W6DIR X188WORK X195WORK X202WORK WORK
  python3 -m experiments.claude_x212_tight_gate one CNF TRUTH OUTDIR NAME   (v7k13h worker)
Written by Opus (Claude Opus 5.5) for todo.md task X212.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x212-tight-gate')
SLOT = 5.0
ARMS = {'v7k13h': 'experiments.claude_x212_tight_gate', 'v7k13': 'experiments.claude_x209_v7k13'}


def gate(cnf):
    import experiments.claude_x125_policy_v7i as P
    import experiments.claude_x151_matching_search as X151
    try:
        rec = X151.recognize(cnf)
    except Exception:
        return False
    if not rec:
        return False
    edge, noise, n = rec
    return n >= 100 and len(noise) <= len(edge) and not P.xor_triples(cnf)


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x160_weighted_probsat as X160
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    g = gate(cnf)
    say(attempt='hall_gate', result='fired' if g else 'none', route_cpu=round(time.process_time() - t0, 3))
    if g:
        t0 = time.process_time()
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'x212:{h}'), t0 + SLOT, True)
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
    import experiments.claude_x209_v7k13 as X209
    X209.worker(cnf_path, truth, outdir, name)


def sizing(w6):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    s = json.loads(Path('experiments/results/x200-hall-slot/run.json').read_text())
    srcs = {x['aliases'][0]['name']: x for x in json.loads((Path(w6) / 'sources.json').read_text())}
    out = []
    for nm in sorted(s['gate']['w6_fired_names']):
        x = srcs[nm]
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{x['id']}.cnf").read_bytes())]
        if gate(cnf):
            out.append(dict(id=f"w6_{x['id']}", name=nm, truth=x.get('truth'), path=str(Path(w6) / 'src' / f"{x['id']}.cnf")))
    return out


def run(w6, x188work, x195work, x202work, work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    items = sizing(w6)
    fired_w6 = [i['name'] for i in items]
    for tag, wd, res in (('x188', x188work, 'experiments/results/x188-heldout/run.jsonl'), ('x195', x195work, 'experiments/results/x195-heldout2/run.jsonl'),
                         ('x202', x202work, 'experiments/results/x202-heldout3/run.jsonl')):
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
            for a in (('v7k13h', 'v7k13') if (k + rep) % 2 == 0 else ('v7k13', 'v7k13h')):
                r = V7J.call_full(ARMS[a], Path(it['path']), 'None', certs, f"{it['id']}_{rep}__{a}")
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, f"{it['id']}_{rep}__{a}")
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
    s = dict(w6_fired=fired_w6, n=len(rows),
             by_group={pre: dict(n=len(grp(pre)), v7k13h=sum(ok(r, 'v7k13h') for r in grp(pre)), v7k13=sum(ok(r, 'v7k13') for r in grp(pre)),
                                 gate_fired=sum(r['v7k13h_0'].get('gate') == 'fired' for r in grp(pre))) for pre in ('w6_', 'x188_', 'x195_', 'x202_')},
             stable_gain=[r['id'] for r in rows if ok(r, 'v7k13h') and not anyok(r, 'v7k13')],
             stable_loss=[r['id'] for r in rows if ok(r, 'v7k13') and not anyok(r, 'v7k13h')],
             unstable=[r['id'] for r in rows if anyok(r, 'v7k13h') != ok(r, 'v7k13h') or anyok(r, 'v7k13') != ok(r, 'v7k13')],
             gate_fired_unsat=[r['id'] for r in rows if r['truth'] is False and r['v7k13h_0'].get('gate') == 'fired'],
             wrong=sum(1 for r in rows for a in ARMS for k in range(2)
                       if r[f'{a}_{k}']['result'] == 'certified' and r['truth'] is not None and ans(r, a, k) is not None and ans(r, a, k) != r['truth']),
             replay_failures=[(r['id'], a, k) for r in rows for a in ARMS for k in range(2)
                              if r[f'{a}_{k}']['result'] == 'certified' and not str(r[f'{a}_{k}'].get('replay', '')).endswith('ok')],
             max_cpu={a: max([r[f'{a}_{k}']['cpu'] for r in rows for k in range(2) if r[f'{a}_{k}']['result'] == 'certified'] or [0]) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:7])
    else:
        worker(*sys.argv[2:6])
