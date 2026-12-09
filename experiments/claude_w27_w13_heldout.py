"""W27: held-out test of W13's order-invariant hole classes.

Frozen before any run: W13's patch (claude_w13_invariant_holes.py, hashed)
on V81's capacity step, against V81 unpatched. Presentations never used:
weak PHP UNSAT with V72's bubble / commander / order / adder encodings at
k = 2, 3, 4 and n = 12, 24, 48 (inputs over 300,000 clauses skipped) and
V69 timetabling UNSAT at a = 90, 150, 210 (seed 2027); each original and 5
fresh clause shuffles (seeds 100-104). 10 CPU s per arm, trial(). Every
input W13 decides on shuffle seed 100 gets its capacity certificate emitted
and checked by verifier/verify_certificate.py.

Run from the repository root:
  python3 -m experiments.claude_w27_w13_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w27_w13_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W27.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w27-w13-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_w13_invariant_holes.py', 'experiments/claude_v74_single_clause_holes.py',
               'experiments/claude_v81_fast_capacity.py', 'experiments/claude_v68_direct_proofs.py',
               'experiments/claude_w27_w13_heldout.py']


def items():
    import experiments.claude_v69_timetabling as V69
    out = []
    for e in ('bubble', 'commander', 'order', 'adder'):
        for k in (2, 3, 4):
            for n in (12, 24, 48):
                raw = [tuple(c) for c in V72.wphp(k, n, False, e)]
                if len(raw) > 300_000:
                    continue
                out.append((f'wphp_{e}', f'{e}_{k}_{n}', raw))
    rng = random.Random(2027)
    for a in (90, 150, 210):
        out.append(('timetable', f'tt_{a}', [tuple(c) for c in V69.instance(rng, a, 2, 0, False)]))
    pres = []
    for fam, name, raw in out:
        pres.append((fam, name, 'original', raw))
        for seed in range(100, 105):
            sh = list(raw)
            random.Random(seed).shuffle(sh)
            pres.append((fam, name, f'shuffle{seed}', sh))
    return pres


def refined(raw, work):
    with W13.installed():
        return V81.route(raw, work)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(family=f, name=n, presentation=p, clauses=len(c),
                     sha256=source_hash(R.physical_normalize(c, Counter()))) for f, n, p, c in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    import experiments.claude_v64_emit_capacity as V64
    import experiments.claude_v71_emit_tree as V71
    import experiments.claude_v100_emit_parity as V100
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert [(f, n, p) for f, n, p, _ in xs] == [(m['family'], m['name'], m['presentation']) for m in man['inputs']]
    certs = OUT / 'certs'
    certs.mkdir(exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for f, n, p, cnf in xs:
            row = dict(family=f, name=n, presentation=p)
            for tag, r in (('v81', V81.route), ('w13', refined)):
                t = V89.safe_trial(cnf, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            if row['w13'] and p == 'shuffle100':
                with W13.installed():
                    cert = V74.find(cnf)
                if cert:
                    V64.write(certs, f'{n}_{p}', cnf, V71.holes_out(cert), cert['pigeons'])
                    row['cert'] = f'{n}_{p}'
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    ver = V100.verify(certs)
    for r in rows:
        if 'cert' in r:
            r['cert_verified'] = bool(ver.get(r['cert'], {}).get('verified'))
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        for kind in ('original', 'shuffle'):
            g = [r for r in rows if r['family'] == f and r['presentation'].startswith(kind)]
            s[f'{f}|{kind}'] = dict(n=len(g), v81=sum(r['v81'] for r in g), w13=sum(r['w13'] for r in g),
                                    cpu_v81=round(sum(r['v81_cpu'] for r in g), 1), cpu_w13=round(sum(r['w13_cpu'] for r in g), 1))
    s['certificates'] = dict(emitted=sum('cert' in r for r in rows), verified=sum(r.get('cert_verified', False) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
