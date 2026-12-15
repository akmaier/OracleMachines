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


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:7])
    else:
        worker(*sys.argv[2:6])
