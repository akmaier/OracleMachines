"""X114: v7d (X113) against v7b (Y2) on the unrenamed training panels (measured alternative, after X113).

v7d's code differs from v7b's only inside the two `if split and holes and max(local) <= CAP` branches (X108's
order_hole instead of X87's, caps 2,200 instead of 1,100 / 1,200); everything before and outside them is the same
copied code, and both branches compute `split` from the same X60.holes_of(cnf) (X41.extend does not touch it). So on
a source where artificial_split(holes) is False, or holes_of yields no holes, the two policies run identical code
and give identical results. Screen: one cold process per source (RLIMIT_CPU = 20 s) computes holes_of and v7b's
artificial_split; every source where the split fires, the screen fails, or the screen times out is paired cold
(v7d vs v7b, RLIMIT_CPU = 10 s each, alternating order, 3 jobs, both manifests checked); the rest are counted as
identical by construction.
Panels: W6, W24, W94, X102 (the training panels of v7 / v7b).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x114_v7d_training W6DIR W24DIR W94DIR X102DIR WORKDIR
  python3 -m experiments.claude_x114_v7d_training screen CNF   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X114.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/x114-v7d-training')


def screen(cnf_path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (20, 21))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x60_shape_classes as X60
    import experiments.claude_y2_policy_v7b as Y2
    import verify_certificate_v4 as V4
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    try:
        _, holes = X60.holes_of(cnf)
    except Exception as e:
        print(json.dumps(dict(screen='holes_error', error=repr(e)[:100])))
        return
    if not holes:
        print(json.dumps(dict(screen='no_holes')))
        return
    split = Y2.artificial_split(holes, V4)
    print(json.dumps(dict(screen='split' if split else 'no_split', holes=len(holes), max_local=max(len(h['local']) for h in holes))))


def do_screen(path):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x114_v7d_training', 'screen', str(path)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    if ev:
        return ev[-1]
    return dict(screen='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error')


def main(w6, w24, w94, x102, work):
    import experiments.claude_u1_union as U
    import experiments.claude_x113_policy_v7d as X113
    import experiments.claude_y2_policy_v7b as Y2
    for m in (X113.MANIFEST, Y2.MANIFEST):
        for f, hh in json.loads(m.read_text())['files'].items():
            assert U.file_hash(f) == hh, f'{f} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    items = []
    for panel, d in (('w6', w6), ('w24', w24), ('w94', w94), ('x102', x102)):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            items.append(dict(panel=panel, id=s['id'], truth=s.get('truth'), sha256=s.get('sha256'), path=str(Path(d) / 'src' / f"{s['id']}.cnf")))
    scr_log = OUT / 'screen.jsonl'
    done = {(json.loads(l)['panel'], json.loads(l)['id']): json.loads(l) for l in scr_log.open()} if scr_log.exists() else {}
    todo = [it for it in items if (it['panel'], it['id']) not in done]
    with ThreadPoolExecutor(3) as ex, scr_log.open('a') as f:
        for it, sc in zip(todo, ex.map(lambda it: do_screen(it['path']), todo)):
            r = dict(panel=it['panel'], id=it['id'], **sc)
            done[(it['panel'], it['id'])] = r
            f.write(json.dumps(r) + '\n')
            f.flush()
    paired = [it for it in items if done[(it['panel'], it['id'])]['screen'] in ('split', 'timeout', 'error', 'holes_error')]
    print(json.dumps(dict(screened=len(items), paired=len(paired))), flush=True)

    def pair(t):
        i, it = t
        res = {}
        for a in (('v7d', 'v7b') if i % 2 == 0 else ('v7b', 'v7d')):
            mod = 'experiments.claude_x113_policy_v7d' if a == 'v7d' else 'experiments.claude_y2_policy_v7b'
            res[a] = X113.call(mod, it['path'], str(it['truth']), work / 'certs', f"{it['panel']}_{it['id']}__{a}")
        return dict({k: v for k, v in it.items() if k != 'path'}, screen=done[(it['panel'], it['id'])], **res)
    rows = []
    with ThreadPoolExecutor(3) as ex, (OUT / 'run.jsonl').open('w') as f:
        for row in ex.map(pair, enumerate(paired)):
            rows.append(row)
            f.write(json.dumps(row) + '\n')
            f.flush()
            print(json.dumps(dict(panel=row['panel'], id=row['id'], v7d=(row['v7d']['result'], row['v7d']['route'], row['v7d']['cpu']),
                                  v7b=(row['v7b']['result'], row['v7b']['route'], row['v7b']['cpu']))), flush=True)
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(screen={p: dict(n=sum(it['panel'] == p for it in items),
                             **{k: sum(it['panel'] == p and done[(it['panel'], it['id'])]['screen'] == k for it in items)
                                for k in ('split', 'no_split', 'no_holes', 'timeout', 'error', 'holes_error')}) for p in ('w6', 'w24', 'w94', 'x102')})
    for p in ('w6', 'w24', 'w94', 'x102', 'all'):
        g = [r for r in rows if p == 'all' or r['panel'] == p]
        plus = sum(ok(r, 'v7d') and not ok(r, 'v7b') for r in g)
        minus = sum(ok(r, 'v7b') and not ok(r, 'v7d') for r in g)
        both = [r for r in g if ok(r, 'v7d') and ok(r, 'v7b')]
        s[p] = dict(paired=len(g), v7d=sum(ok(r, 'v7d') for r in g), v7b=sum(ok(r, 'v7b') for r in g), v7d_only=[r['id'] for r in g if ok(r, 'v7d') and not ok(r, 'v7b')],
                    v7b_only=[r['id'] for r in g if ok(r, 'v7b') and not ok(r, 'v7d')],
                    sign_test_p=round(sum(comb(plus + minus, j) for j in range(min(plus, minus) + 1)) * 2 / 2 ** (plus + minus), 4) if plus + minus else None,
                    both=len(both), cpu_v7d_minus_v7b_on_both=round(sum(r['v7d']['cpu'] - r['v7b']['cpu'] for r in both), 3),
                    wrong=sum(r[a]['result'] == 'wrong' for r in g for a in ('v7d', 'v7b')),
                    rejected_or_error=sum(r[a]['result'] in ('rejected', 'error') for r in g for a in ('v7d', 'v7b')))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'screen':
        screen(sys.argv[2])
    else:
        main(*sys.argv[1:6])
