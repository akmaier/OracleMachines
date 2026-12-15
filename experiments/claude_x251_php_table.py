"""X251: stored class proofs for php_mix k = 3 in the family pre-route (v7k23t).

X231: on php_mix k = 3 the six class proofs (tree-counter CDCL + X54 trim, in v7j's shape route) are ~50 % of the step
sum (n = 33: 5.6 of 12.0 s) and the route leaves the clock at n ~ 27-29 alone (n ~ 23 under load). X245: the canonical
ordering has only constant-factor headroom. Checked first here: X208.construct_f with X208's own family proofs (X46's
explicit certificates) on X231's inputs takes 21-28 s plus 11-14 s of v4 check (n = 25 / 33) -- much slower, because
X46 builds whole wphp certificates; so the table holds CDCL proofs instead.
Table (`build`): for the six encodings, k = 3 and m = 3n + 1, n = 21-41: the plain hole (the encoding function on
m pigeon literals), the tree counter's at-least-(k + 1) clauses, V89 CDCL, X54 trim, RUP-checked by verify_certificate;
each entry also stores its canonical order (X208.family_canon under X87.RULE 'first_largest', the rule X214's pre-route
uses for the input holes -- with the default rule, totalizer and adder classes did not transport), so lookups do not
recompute it. Entries are written to
this module's entries/ directory (not committed; sizes and hashes in build.json).
v7k23t = v7k23 (X257) with X216's family_class over the six encodings reading this table first (X216.hole_entry
replaced; entries missing from the table fall back to X216 / X208 as before), X208.family_class = X216.family_class, and
X213.PRE_ENCS = the six encodings, with X213.possible narrowed so the gate fires only when every hole is an order /
sinz hole (as before) or has a table entry of its size, so X214's family gate and pre-route take php_mix holes; the route's certificate is
oracle-cert-4 (checked by v4 in process, replayed by v11).
Measured: X231's step sums with the table (pre-route on X231's inputs), and v7k23t vs v7k23 on the panels' php_mix
sources (X202-X253) and all of W6 (the gate now fires on more encodings).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x251_php_table build
  python3 -m experiments.claude_x251_php_table pair WORK x202-heldout3=DIR ...
  python3 -m experiments.claude_x251_php_table w6 W6DIR WORK
  python3 -m experiments.claude_x251_php_table one CNF TRUTH OUTDIR NAME   (v7k23t worker)
Written by Opus (Claude Opus 5.5) for todo.md task X251.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x251-php-table')
ENTRIES = OUT / 'entries'
ENCS = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
NS = tuple(range(21, 42))
_T = {}


def build_one(cfg):
    enc, n = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    k, m = 3, 3 * n + 1
    fn = V72.ENC.get(enc) or V62.ENC.get(enc)
    fresh = V62.Fresh(m)
    lits = list(range(1, m + 1))
    local = [list(c) for c in fn(lits, k, fresh) if c]
    top = max([abs(l) for c in local for l in c] + lits)
    prob = [tuple(c) for c in V1.normalize(local + V1.tree_at_least(lits, k + 1, top))]
    t0 = time.process_time()
    r = V89.cdcl(prob, Counter())
    if r[0] != 'UNSAT':
        return dict(enc=enc, n=n, m=m, result='not unsat')
    proof = X54.trim(prob, [list(c) for c in r[1]])
    ok, why = V1.check_rup(V1.normalize(prob), proof)
    F = dict(lits0=lits, local0=local, top0=top, counter='tree', proof=proof, c=k, canon=None)
    import experiments.claude_x103_target_cells as X87
    X87.RULE[0] = 'first_largest'                 # the rule X214's pre-route orders the input holes with
    X208.family_canon(F)
    ENTRIES.mkdir(parents=True, exist_ok=True)
    f = ENTRIES / f'{enc}_{k}_{m}.json'
    f.write_text(json.dumps(F))
    return dict(enc=enc, n=n, m=m, result='ok' if ok else f'rejected {why}', lines=len(proof), cpu=round(time.process_time() - t0, 2),
                bytes=f.stat().st_size, sha256=hashlib.sha256(f.read_bytes()).hexdigest())


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        log = sorted(pool.map(build_one, [(e, n) for n in NS for e in ENCS]), key=lambda r: (r['enc'], r['n']))
    (OUT / 'build.json').write_text(json.dumps(dict(entries=sum(r['result'] == 'ok' for r in log), cpu_total=round(sum(r.get('cpu', 0) for r in log), 1), log=log), indent=1))
    print(json.dumps(dict(entries=sum(r['result'] == 'ok' for r in log), cpu_total=round(sum(r.get('cpu', 0) for r in log), 1))))


def install():
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x213_family_pre as X213
    import experiments.claude_x216_hole_table as X216
    base = X216.hole_entry

    def hole_entry(enc, k, m):
        key = f'{enc}_{k}_{m}'
        if key not in _T:
            f = ENTRIES / f'{key}.json'
            _T[key] = json.loads(f.read_text()) if f.exists() else None
        if _T[key] is not None:
            return _T[key]
        return base(enc, k, m)

    def possible(holes, k, encs):
        # the gate: every hole matches order / sinz by size (X208 builds those on demand, as in v7k23), or a table entry
        for h in holes:
            m = len(h['lits'])
            if not (any(X213.hole_size(e, k, m) == len(h['local']) for e in ('order', 'sinz'))
                    or any((F := hole_entry(e, k, m)) is not None and f'{e}_{k}_{m}' in _T and _T[f'{e}_{k}_{m}'] is not None
                           and len(F['local0']) == len(h['local']) for e in ENCS)):
                return False
        return True
    X216.ENCS = ENCS
    X216.hole_entry = hole_entry
    X208.family_class = X216.family_class
    X213.PRE_ENCS = ENCS
    X213.possible = possible


def worker(cnf_path, truth, outdir, name):
    install()
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def pair(work, *pairs):
    src = Path('experiments/claude_x240_v7k19.py').read_text()
    for o, n in (("if r['family'] == 'adder_chain':", "if r['family'] == 'php_mix':"), ("'pair.jsonl'", "'panels.jsonl'"), ("'pair.json'", "'panels.json'")):
        assert o in src
        src = src.replace(o, n)
    src = src.replace("'v7k19'", "'v7k23t'").replace("'v7k18'", "'v7k23'")
    g = {'__name__': 'x240_for_x251'}
    exec(compile(src, 'x240_for_x251', 'exec'), g)
    g['ARMS'].clear()
    g['ARMS'].update({'v7k23t': 'experiments.claude_x251_php_table', 'v7k23': 'experiments.claude_x257_cdcl_first'})
    g['OUT'] = OUT
    g['pair'](work, *pairs)


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
    elif sys.argv[1] == 'pair':
        pair(sys.argv[2], *sys.argv[3:])
    elif sys.argv[1] == 'w6':
        import experiments.claude_x238_w6 as W
        W.ARMS.clear()
        W.ARMS.update({'v7k18a': 'experiments.claude_x251_php_table', 'v7k17': 'experiments.claude_x257_cdcl_first'})
        W.OUT = OUT / 'w6'
        W.main(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
