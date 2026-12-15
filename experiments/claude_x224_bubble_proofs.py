"""X224: stored hole proofs for bubble only, inside the shape route (after tree / construct), with a wider n grid (v7jB).

X216: a pre-route over stored proofs for commander / bubble / totalizer ties v7jF2 (+2 -2): it wins renamed bubble wphp at
n = 96 (the only route there) and loses commander / totalizer, whose tree / construct routes are faster; its table has
only n = 48 / 64 / 96.
Here:
  table      X216's bubble entries plus bubble at n = 40, 52, 56, 72, 84, 88 (k = 2, 3, 4), built the same way
             (plain hole from the encoding function, tree-counter CDCL refutation, X54 trim, RUP-checked), stored one file
             per entry in this module's entries/ directory (not committed; sizes and hashes in build.json)
  v7jB       X213's v7jF2 (order / sinz family pre-route, X208's construct_f with order / sinz / adder family proofs and
             CDCL fallback in v7j's shape route) with construct_f's family proofs extended to bubble from the table: the
             stored proof is used only where v7j's own route order reaches the shape route, i.e. after tree / construct
Paired v7jB vs v7jF2 on X216's 66 commander / bubble / totalizer wphp sources (10 s CPU, X207's v8 replay).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x224_bubble_proofs build
  python3 -m experiments.claude_x224_bubble_proofs run X199WORK X191WORK X202WORK X211WORK WORK
  python3 -m experiments.claude_x224_bubble_proofs one CNF TRUTH OUTDIR NAME   (v7jB worker)
Written by Opus (Claude Opus 5.5) for todo.md task X224.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x224-bubble-proofs')
ENTRIES = OUT / 'entries'
X216_ENTRIES = Path('experiments/results/x216-hole-table/entries')
NEW_N = (40, 52, 56, 72, 84, 88)
_C = {}


def build():
    sys.path.insert(0, 'verifier')
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    ENTRIES.mkdir(parents=True, exist_ok=True)
    log = []
    fn = V72.ENC['bubble']
    for k in (2, 3, 4):
        for n in NEW_N:
            m = k * n + 1
            fresh = V62.Fresh(m)
            lits = list(range(1, m + 1))
            local = [list(c) for c in fn(lits, k, fresh) if c]
            top = max([abs(l) for c in local for l in c] + lits)
            prob = [tuple(c) for c in V1.normalize(local + V1.tree_at_least(lits, k + 1, top))]
            t0 = time.process_time()
            try:
                r = V93.run_slice(lambda: V89.cdcl(prob, Counter()), 600.0)
            except (V93.Slice, TimeoutError):
                r = None
            if not r or r[0] != 'UNSAT':
                log.append(dict(k=k, n=n, m=m, result='no proof', cpu=round(time.process_time() - t0, 2)))
                print(json.dumps(log[-1]), flush=True)
                continue
            proof = X54.trim(prob, [list(c) for c in r[1]])
            ok, why = V1.check_rup(V1.normalize(prob), proof)
            e = dict(lits0=lits, local0=local, top0=top, counter='tree', proof=proof, c=k, canon=None)
            f = ENTRIES / f'bubble_{k}_{m}.json'
            f.write_text(json.dumps(e))
            log.append(dict(k=k, n=n, m=m, result='ok' if ok else f'rejected {why}', cpu=round(time.process_time() - t0, 2), lines=len(proof),
                            bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
            print(json.dumps(log[-1]), flush=True)
    (OUT / 'build.json').write_text(json.dumps(dict(entries=sum(x['result'] == 'ok' for x in log), cpu_total=round(sum(x['cpu'] for x in log), 1), log=log), indent=1))


def hole_entry(enc, k, m):
    import experiments.claude_x208_family_proof as X208
    if enc != 'bubble':
        return X208.family_hole(enc, k, m)
    key = f'bubble_{k}_{m}'
    if key not in _C:
        f = next((d / f'{key}.json' for d in (ENTRIES, X216_ENTRIES) if (d / f'{key}.json').exists()), None)
        _C[key] = json.loads(f.read_text()) if f else None
    return _C[key]


def install():
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x216_hole_table as X216
    X216.ENCS = ('order', 'sinz', 'adder', 'bubble')
    X216.hole_entry = hole_entry
    X208.family_class = X216.family_class


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x213_family_pre as X213
    install()
    X213.worker(cnf_path, truth, outdir, name)


def run(x199work, x191work, x202work, x211work, work):
    import experiments.claude_x216_hole_table as X216
    src = Path('experiments/claude_x216_hole_table.py').read_text()
    assert "arms = {'v7jT': 'experiments.claude_x216_hole_table', 'v7jF2': 'experiments.claude_x213_family_pre'}" in src
    X216.OUT = OUT
    orig_run = X216.run
    import types
    code = src.replace("arms = {'v7jT': 'experiments.claude_x216_hole_table', 'v7jF2': 'experiments.claude_x213_family_pre'}",
                       "arms = {'v7jT': 'experiments.claude_x224_bubble_proofs', 'v7jF2': 'experiments.claude_x213_family_pre'}")
    mod = types.ModuleType('x216_for_x224')
    mod.__dict__['__name__'] = 'x216_for_x224'
    exec(compile(code, 'x216_for_x224', 'exec'), mod.__dict__)
    mod.OUT = OUT
    mod.run(x199work, x191work, x202work, x211work, work)


def worker_pre(cnf_path, truth, outdir, name):
    """v7jBp: v7jB with bubble also in X213's pre-route encodings (order / sinz / bubble)."""
    import experiments.claude_x213_family_pre as X213
    install()
    X213.PRE_ENCS = ('order', 'sinz', 'bubble')
    X213.worker(cnf_path, truth, outdir, name)


def run_pre(x224work):
    """v7jBp vs v7jF2 on the bubble UNSAT sources of X224's run (bytes from its sources, as listed in run.jsonl)."""
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    rows = [json.loads(l) for l in (OUT / 'run.jsonl').open()]
    items = [r for r in rows if 'bubble' in r['id'] and not r['sat']]
    certs = Path(x224work) / 'certs_pre'
    certs.mkdir(parents=True, exist_ok=True)
    out = []
    for i, it in enumerate(items):
        row = dict(id=it['id'])
        for a, m in ((('v7jBp', 'experiments.claude_x224_bubble_proofs'), ('v7jF2', 'experiments.claude_x213_family_pre')) if i % 2 == 0 else
                     (('v7jF2', 'experiments.claude_x213_family_pre'), ('v7jBp', 'experiments.claude_x224_bubble_proofs'))):
            mod_arg = m
            r = V7J.call_full(mod_arg, Path(it['path']), 'None', certs, f"{it['id']}__{a}") if a == 'v7jF2' else _call_pre(Path(it['path']), certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r.pop('attempts', None)
            row[a] = r
        out.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'pre.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in out))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(n=len(out), v7jBp=sum(ok(r, 'v7jBp') for r in out), v7jF2=sum(ok(r, 'v7jF2') for r in out),
             v7jBp_only=[r['id'] for r in out if ok(r, 'v7jBp') and not ok(r, 'v7jF2')], v7jF2_only=[r['id'] for r in out if ok(r, 'v7jF2') and not ok(r, 'v7jBp')],
             replay_failures=[(r['id'], a) for r in out for a in ('v7jBp', 'v7jF2') if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')])
    (OUT / 'pre.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


def _call_pre(cnf, d, name):
    import subprocess
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x224_bubble_proofs', 'pre', str(cnf), 'None', str(d), name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'])
    return dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0)


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:7])
    elif sys.argv[1] == 'runpre':
        run_pre(sys.argv[2])
    elif sys.argv[1] == 'pre':
        worker_pre(*sys.argv[2:6])
    else:
        worker(*sys.argv[2:6])
