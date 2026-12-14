"""X209: direct drop_pred models in the policy (v7k13 = X204's blind direct model, then v7k12).

X202: ordering_70_drop_pred is uncertified by v7k12 (its sat_shape-gated CDCL slice is 1 s; CDCL needs 2-19 s beyond
n = 50, X204); X204's blind direct model (n - 1 variable-disjoint predecessor clauses, antisymmetry partners in literal
space, the element without a predecessor clause first in a total order, checked on every clause; declines on the full
UNSAT principle) certifies drop_pred up to n = 80 in <= 0.43 s.
v7k13's worker: parse once (the parse is handed to v7k12 through a VM.read_dimacs memo), X204.direct; a model is
written as oracle-model-1 and checked by verify_model; otherwise X201's v7k12 worker unchanged.
Measured:
  gate     X204.direct's CPU and outcome on all 3,500 W6 sources (where does it fire, what does a decline cost)
  paired   v7k13 vs v7k12, one cold process each, 10 s CPU, artifacts replayed by X207's v8 replay, on ordering
           drop_pred n = 45, 60, 70, 80, 100, 120 (X75-transformed and V88-renamed, seeds 'x209:<n>:<form>'), W6's
           ordering_drop_pred family and X202's two drop_pred sources (hashes checked)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x209_v7k13 run W6DIR X202WORK WORK
  python3 -m experiments.claude_x209_v7k13 one CNF TRUTH OUTDIR NAME   (v7k13 worker)
Written by Opus (Claude Opus 5.5) for todo.md task X209.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x209-v7k13')
ARMS = {'v7k13': 'experiments.claude_x209_v7k13', 'v7k12': 'experiments.claude_x201_v7k12'}


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x204_drop_pred as X204
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    parsed = VM.read_dimacs(raw)
    orig_read = VM.read_dimacs
    VM.read_dimacs = lambda data, *a, **kw: parsed if isinstance(data, (bytes, bytearray)) and data == raw else orig_read(data, *a, **kw)
    cnf = [tuple(c) for c in parsed]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    t0 = time.process_time()
    m = X204.direct(cnf)
    if m is not None:
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        p = out / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in m.items() if b))))
        ok, why = VM.verify(p)
        wrong = truth == 'False'
        r = 'certified' if ok and not wrong else 'wrong' if ok else 'rejected'
        say(attempt='drop_pred_direct', result=r, reason=why, route_cpu=round(time.process_time() - t0, 3))
        if r in ('certified', 'wrong'):
            say(final=r, route='drop_pred_direct', answer=True, sha256=h)
            return
        for q in out.glob(f'{name}.*'):
            q.unlink()
    else:
        say(attempt='drop_pred_direct', result='none', route_cpu=round(time.process_time() - t0, 3))
    import experiments.claude_x201_v7k12 as X201
    X201.worker(cnf_path, truth, outdir, name)


def run(w6, x202work, work):
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x204_drop_pred as X204
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_x75_class_invariance as X75
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    gate, fired = [], []
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    for s in srcs:
        cnf = [tuple(c) for c in VM.read_dimacs((Path(w6) / 'src' / f"{s['id']}.cnf").read_bytes())]
        t0 = time.process_time()
        m = X204.direct(cnf)
        gate.append((round(time.process_time() - t0, 3), s['aliases'][0]['name']))
        if m is not None:
            fired.append(s['aliases'][0]['name'])
    gate.sort(reverse=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    items = []
    for n in (45, 60, 70, 80, 100, 120):
        raw = [tuple(c) for c in V43.ordering(n)]
        sat = raw[:-n] + raw[-n + 1:]
        for form, cnf in (('transformed', X75.transform(sat, f'x209:{n}:t')), ('renamed', V88.rename(sat, f'x209:{n}:r'))):
            p = work / 'src' / f'drop_pred_{n}_{form}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
            items.append(dict(id=p.stem, n=n, path=str(p)))
    for s in srcs:
        nm = s['aliases'][0]['name']
        if nm.startswith('ordering_drop_pred'):
            items.append(dict(id=f'w6_{nm}', n=int(nm.rsplit('_', 1)[1]), path=str(Path(w6) / 'src' / f"{s['id']}.cnf")))
    x202 = {r['id']: r for r in map(json.loads, open('experiments/results/x202-heldout3/run.jsonl'))}
    for sid in ('ordering__45_drop_pred', 'ordering__70_drop_pred'):
        p = Path(x202work) / 'src' / f'{sid}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x202[sid]['sha256']
        items.append(dict(id=f'x202_{sid}', n=int(sid.split('__')[1].split('_')[0]), path=str(p)))
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7k13', 'v7k12') if i % 2 == 0 else ('v7k12', 'v7k13')):
            r = V7J.call_full(ARMS[a], Path(it['path']), 'True', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r.pop('attempts', None)
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(gate=dict(w6_fired=fired, cpu_total=round(sum(g for g, _ in gate), 1), cpu_top=gate[:6]),
             n=len(rows), v7k13=sum(ok(r, 'v7k13') for r in rows), v7k12=sum(ok(r, 'v7k12') for r in rows),
             v7k13_only=[r['id'] for r in rows if ok(r, 'v7k13') and not ok(r, 'v7k12')], v7k12_only=[r['id'] for r in rows if ok(r, 'v7k12') and not ok(r, 'v7k13')],
             wrong=sum(r[a]['result'] == 'wrong' for r in rows for a in ARMS),
             replay_failures=[(r['id'], a) for r in rows for a in ARMS if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             table={r['id']: {a: (r[a]['result'], r[a]['route'], r[a]['cpu']) for a in ARMS} for r in rows})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'table'}, indent=1))
    for k, v in s['table'].items():
        print(k, v)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        worker(*sys.argv[2:6])
