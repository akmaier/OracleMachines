"""X176: v7k12 = v7k11 with the ordering forms cached inside the shape route as well.

X175: v7k11 (class cache inside v7k6's shape route) is safe on W6 but gives no n = 48 stream gain, because every query
re-runs the full ordering inside the 8 s shape slice before any class CDCL. v7k12 adds, inside the same route only:
  X145's ordering wrapper keeps per route call a known set of ('x139', signature, form) entries; v7k12 seeds that set,
  the first time the wrapper sees it, with the entries stored in <X158_CACHE>/x139_forms.json, and appends every new
  entry to that file as soon as the wrapper adds it (write-through).
A later presentation of the same holes then searches for a stored form (X103's early exit on known forms) instead of
starting from nothing. Class proofs are cached as in v7k11. No other route changes; without X158_CACHE it is v7k6.
Runs: stream (X168's frozen 44 queries, v7k12 vs v7k11, each sequential with its own cache); W6 (vs v7j, all 3,500,
X175's harness) only if the stream shows a gain.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x176_v7k12 stream X168PANEL
  python3 -m experiments.claude_x176_v7k12 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X176.
"""
import json
import os
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/x176-v7k12')


def install_forms():
    cdir = os.environ.get('X158_CACHE')
    if not cdir:
        return
    cd = Path(cdir)
    cd.mkdir(parents=True, exist_ok=True)
    ff = cd / 'x139_forms.json'
    stored = [tuple([e[0], tuple(e[1]), e[2]]) for e in json.loads(ff.read_text())] if ff.exists() else []
    seen = set(stored)
    seeded = set()
    import experiments.claude_x103_target_cells as X103
    inner = X103.order_hole                                   # X145's wrapper (installed before this)

    def order_hole(lits, local, stats, known):
        if known is not None and id(known) not in seeded:
            seeded.add(id(known))
            known |= set(stored)
        o = inner(lits, local, stats, known)
        if known is not None:
            new = [x for x in known if isinstance(x, tuple) and len(x) == 3 and x[0] == 'x139' and x not in seen]
            if new:
                seen.update(new)
                stored.extend(new)
                tmp = cd / '.x139_forms.tmp'
                tmp.write_text(json.dumps([[a, list(b), c] for a, b, c in stored]))
                tmp.rename(ff)
        return o
    X103.order_hole = order_hole


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x145_v7j6 as X145
    import experiments.claude_x175_v7k11 as X175
    X145.install()
    install_forms()
    X175.install_cache()
    import experiments.claude_aa17_cost_gate as AA17
    AA17.worker(cnf_path, truth, outdir, name)


def stream(panel):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    panel = Path(panel)
    items = json.loads((panel / 'sources.json').read_text())
    res = {}
    for arm, mod in (('v7k11', 'experiments.claude_x175_v7k11'), ('v7k12', 'experiments.claude_x176_v7k12')):
        cache = panel / f'cache_x176_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (panel / f'certs_x176_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            r = V7J.call_full(mod, panel / 'src' / f"{it['id']}.cnf", 'None', panel / f'certs_x176_{arm}', f"{it['id']}__{arm}")
            r['class_files'] = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'], r['class_files'])), flush=True)
    rows = [dict(it, v7k11=a, v7k12=b) for it, a, b in zip(items, res['v7k11'], res['v7k12'])]
    (OUT / 'stream.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k12=sum(ok(r, 'v7k12') for r in rows), v7k11=sum(ok(r, 'v7k11') for r in rows),
             v7k12_only=[r['id'] for r in rows if ok(r, 'v7k12') and not ok(r, 'v7k11')], v7k11_only=[r['id'] for r in rows if ok(r, 'v7k11') and not ok(r, 'v7k12')],
             by_n={n: dict(v7k12=sum(ok(r, 'v7k12') for r in mix if r['n'] == n), v7k11=sum(ok(r, 'v7k11') for r in mix if r['n'] == n)) for n in sorted({r['n'] for r in mix})},
             w6=dict(v7k12=sum(ok(r, 'v7k12') for r in rows if r['kind'] == 'w6'), v7k11=sum(ok(r, 'v7k11') for r in rows if r['kind'] == 'w6')),
             class_files_end={a: rows[-1][a]['class_files'] for a in ('v7k11', 'v7k12')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k11', 'v7k12')})
    (OUT / 'stream.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'stream':
        stream(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
