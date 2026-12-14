"""X177: v7k13 = v7k11 with canonical ordering in the shape route when the class cache is on.

X176: X139's first-leaf forms (v7k6's ordering wrapper) differ across renamings, so the in-route class cache never hits;
v7k10's n = 48 gains came from X103's canonical forms. v7k13 worker:
  X158_CACHE unset  v7k11 = v7k6 exactly
  X158_CACHE set    v7k (AA17) without X145's first-leaf wrapper, i.e. the shape route orders with X103's canonical
                    search (first-largest, as v7j), whose known set is seeded (once per route call) from
                    <cache>/canon_forms.json and whose new canonical forms are written back right after each hole is
                    ordered (atomic rename); plus v7k11's in-route class cache (X175.install_cache)
No pre-check, no separate slice; routes other than shape / tree are untouched.
Runs: stream (X168's frozen 44 queries, v7k13 vs v7k11, each sequential with its own cache); W6 (vs v7j, all 3,500 with
X175's harness and a fresh cache per source) only if the stream shows a gain.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x177_v7k13 stream X168PANEL
  python3 -m experiments.claude_x177_v7k13 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X177.
"""
import json
import os
from pathlib import Path
import shutil
import sys

OUT = Path('experiments/results/x177-v7k13')


def install_canon_forms(cd):
    import experiments.claude_x103_target_cells as X103
    ff = cd / 'canon_forms.json'
    stored = set(json.loads(ff.read_text())) if ff.exists() else set()
    seeded = set()
    inner = X103.order_hole

    def order_hole(lits, local, stats, known):
        if known is not None and id(known) not in seeded:
            seeded.add(id(known))
            known |= stored
        o = inner(lits, local, stats, known)
        if known is not None:
            new = {x for x in known if isinstance(x, str)} - stored
            if new:
                stored.update(new)
                tmp = cd / '.canon_forms.tmp'
                tmp.write_text(json.dumps(sorted(stored)))
                tmp.rename(ff)
        return o
    X103.order_hole = order_hole


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    cdir = os.environ.get('X158_CACHE')
    if not cdir:
        import experiments.claude_x153_v7k6_portfolio as X153
        return X153.worker(cnf_path, truth, outdir, name)
    cd = Path(cdir)
    cd.mkdir(parents=True, exist_ok=True)
    install_canon_forms(cd)
    import experiments.claude_x175_v7k11 as X175
    X175.install_cache()
    import experiments.claude_aa17_cost_gate as AA17
    AA17.worker(cnf_path, truth, outdir, name)


def stream(panel):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    panel = Path(panel)
    items = json.loads((panel / 'sources.json').read_text())
    res = {}
    for arm, mod in (('v7k11', 'experiments.claude_x175_v7k11'), ('v7k13', 'experiments.claude_x177_v7k13')):
        cache = panel / f'cache_x177_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (panel / f'certs_x177_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            r = V7J.call_full(mod, panel / 'src' / f"{it['id']}.cnf", 'None', panel / f'certs_x177_{arm}', f"{it['id']}__{arm}")
            r['class_files'] = len(list(cache.glob('class_*.json'))) if cache.exists() else 0
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'], r['class_files'])), flush=True)
    rows = [dict(it, v7k11=a, v7k13=b) for it, a, b in zip(items, res['v7k11'], res['v7k13'])]
    (OUT / 'stream.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k13=sum(ok(r, 'v7k13') for r in rows), v7k11=sum(ok(r, 'v7k11') for r in rows),
             v7k13_only=[r['id'] for r in rows if ok(r, 'v7k13') and not ok(r, 'v7k11')], v7k11_only=[r['id'] for r in rows if ok(r, 'v7k11') and not ok(r, 'v7k13')],
             by_n={n: dict(v7k13=sum(ok(r, 'v7k13') for r in mix if r['n'] == n), v7k11=sum(ok(r, 'v7k11') for r in mix if r['n'] == n)) for n in sorted({r['n'] for r in mix})},
             w6=dict(v7k13=sum(ok(r, 'v7k13') for r in rows if r['kind'] == 'w6'), v7k11=sum(ok(r, 'v7k11') for r in rows if r['kind'] == 'w6')),
             class_files_end={a: rows[-1][a]['class_files'] for a in ('v7k11', 'v7k13')},
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k11', 'v7k13')})
    (OUT / 'stream.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'stream':
        stream(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
