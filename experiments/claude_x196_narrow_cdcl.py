"""X196: a narrow CDCL-first trigger (v7k6g): X189's raw CDCL slice only on sat-shape sources, 1 s.

X189: a 2 s raw-CDCL slice in front of v7k6 gains ordering_drop_pred_30 / 40 stably but costs +2.0-2.3 s on the 377 W6
sources CDCL does not decide (two then finish at 9.7-9.8 s). Offline on X189's probe data (2 s CDCL per W6 source),
X175's per-source W6 run and AA11's predicates (this module's `sizing`):
  trigger                       fires   decided in slice   gains*   wasted slices   at risk**
  always, 2 s                    3500        3123            12          377           12
  always, 1 s                    3500        3100             8          400            8
  <= 20,000 clauses, 2 s         2667        2364             5          303            8
  sat_shape (AA11 / Y2), 2 s      324         306             8           18            3
  sat_shape, 1 s                  324         304             7           20            1
  (* not certified by v7k11 in X175 and decided by the probe within the slice; includes ordering_drop_pred_30 / 40
   for every sat_shape and 'always' row. ** certified by v7k11 above 10 - slice - 1 s and not decided.)
Chosen before the paired run: sat_shape with a 1 s slice (the fewest wasted slices and sources at risk with both
ordering_drop_pred gains). v7k6g's worker: Y2.sat_shape_v4 (the predicate v7j's first route already uses); if it
fires, X189's raw V89 CDCL in a 1 s slice (model -> verify_model, refutation -> oracle-cert-1 RUP, verifier v1); else,
or if the slice does not decide, X153's v7k6 worker in the same process (one 10 s clock).
Paired: v7k6g vs v7k6 on every W6 source where sat_shape fires (324; elsewhere v7k6g is v7k6 plus the sat_shape
predicate's cost and one extra parse: measured on all W6 sources), arms alternating, 10 s CPU, 3 jobs, artifacts re-verified
(AA18.replay); every changed verdict replayed twice in both arms.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x196_narrow_cdcl run W6DIR WORK
  python3 -m experiments.claude_x196_narrow_cdcl one CNF TRUTH OUTDIR NAME   (v7k6g worker)
Written by Opus (Claude Opus 5.5) for todo.md task X196.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x196-narrow-cdcl')
SLICE = 1.0
ARMS = {'v7k6g': 'experiments.claude_x196_narrow_cdcl', 'v7k6': 'experiments.claude_x153_v7k6_portfolio'}


def sizing():
    probe = {r['id']: r for r in map(json.loads, open('experiments/results/x189-cdcl-first/probe.jsonl'))}
    aa11 = {r['id']: r for r in map(json.loads, open('experiments/results/aa11-partition/run.jsonl'))}
    x175 = {r['id']: r for r in map(json.loads, open('experiments/results/x175-v7k11/w6/run.jsonl'))}
    dec = lambda i: probe[i]['status'] in ('SAT', 'UNSAT')
    rows = []
    for name, f in (('always', lambda i: True), ('le20k', lambda i: probe[i]['clauses'] <= 20000), ('sat_shape', lambda i: aa11[i]['sat_shape'])):
        fire = [i for i in probe if f(i)]
        for sl in (1.0, 2.0):
            ok = [i for i in fire if dec(i) and probe[i]['cdcl'] <= sl]
            waste = [i for i in fire if i not in set(ok)]
            risk = [i for i in waste if x175[i]['v7k11']['result'] == 'certified' and x175[i]['v7k11']['cpu'] > 10 - sl - 1]
            gain = [i for i in ok if x175[i]['v7k11']['result'] != 'certified']
            rows.append(dict(trigger=name, slice=sl, fires=len(fire), decided=len(ok), gains=len(gain), gain_names=[x175[i]['name'] for i in gain],
                             wasted=len(waste), at_risk=len(risk)))
    return rows, max(r['cpu']['sat_shape'] for r in aa11.values())


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_y2_policy_v7b as Y2
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    fire = bool(Y2.sat_shape_v4(cnf))
    print(json.dumps(dict(attempt='sat_shape_gate', result='fired' if fire else 'none', cpu=round(time.process_time(), 3))), flush=True)
    import experiments.claude_x189_cdcl_first as X189
    if fire:
        X189.SLICE = SLICE
        X189.worker(cnf_path, truth, outdir, name)
    else:
        import experiments.claude_x153_v7k6_portfolio as X153
        X153.worker(cnf_path, truth, outdir, name)


def run(w6, work):
    import experiments.claude_aa18_portfolio as AA18
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    siz, gate_max = sizing()
    sys.path.insert(0, 'verifier')
    import experiments.claude_y2_policy_v7b as Y2
    import verify_model as VM
    gate = []                                         # the gate's own cost on every W6 source: a parse plus sat_shape_v4
    for s_ in json.loads((Path(w6) / 'sources.json').read_text()):
        t0 = time.process_time()
        Y2.sat_shape_v4([tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s_['id']}.cnf").read_bytes())])
        gate.append((round(time.process_time() - t0, 3), s_['aliases'][0]['name']))
    gate.sort(reverse=True)
    aa11 = {r['id']: r for r in map(json.loads, open('experiments/results/aa11-partition/run.jsonl'))}
    srcs = [s for s in json.loads((Path(w6) / 'sources.json').read_text()) if aa11[s['id']]['sat_shape']]
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def one_pair(s, k, tag):
        p = Path(w6) / 'src' / f"{s['id']}.cnf"
        row = {}
        for a in (('v7k6g', 'v7k6') if k % 2 == 0 else ('v7k6', 'v7k6g')):
            r = V7J.call_full(ARMS[a], p, 'None', certs, f"{s['id']}{tag}__{a}")
            if r['result'] == 'certified':
                r['replay'] = AA18.replay(certs, f"{s['id']}{tag}__{a}")
            r.pop('attempts', None)
            row[a] = r
        return row

    def pair(t):
        k, s = t
        return dict(id=s['id'], name=s['aliases'][0]['name'], truth=s.get('truth'), **one_pair(s, k, ''))
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(pair, enumerate(srcs)):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    ok = lambda r, a: r[a]['result'] == 'certified'
    changed = [r for r in rows if ok(r, 'v7k6g') != ok(r, 'v7k6')]
    by_id = {s['id']: s for s in srcs}
    rep = []
    for r in changed:
        for k in range(2):
            x = dict(id=r['id'], rep=k, **one_pair(by_id[r['id']], k, f'_r{k}'))
            rep.append(x)
    (OUT / 'replay.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in rep))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    stable = {}
    for r in changed:
        w = 'v7k6g' if ok(r, 'v7k6g') else 'v7k6'
        l_ = 'v7k6' if w == 'v7k6g' else 'v7k6g'
        xs = [x for x in rep if x['id'] == r['id']]
        stable[r['name']] = dict(first_winner=w, stable=all(ok(x, w) and not ok(x, l_) for x in xs))
    s = dict(sizing=siz, sat_shape_predicate_cpu_max_aa11=gate_max, gate_cpu_total_w6=round(sum(g for g, _ in gate), 1), gate_cpu_top=gate[:8], n=len(rows), v7k6g=sum(ok(r, 'v7k6g') for r in rows), v7k6=sum(ok(r, 'v7k6') for r in rows),
             changed=stable, stable_gain=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k6g'],
             stable_loss=[k for k, v in stable.items() if v['stable'] and v['first_winner'] == 'v7k6'],
             wrong={a: sum(ok(r, a) and r['truth'] is not None and ans(r, a) is not None and ans(r, a) != r['truth'] for r in rows) for a in ARMS},
             replay_failures=[(r['name'], a) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             cdcl_first_certified=sum(r['v7k6g']['route'] == 'cdcl_first' for r in rows if ok(r, 'v7k6g')),
             max_cpu={a: max(r[a]['cpu'] for r in rows if ok(r, a)) for a in ARMS},
             over_9={a: sorted((r['name'], r[a]['cpu']) for r in rows if ok(r, a) and r[a]['cpu'] > 9) for a in ARMS},
             cpu_shared={a: round(sum(r[a]['cpu'] for r in rows if ok(r, 'v7k6g') and ok(r, 'v7k6')), 1) for a in ARMS})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
