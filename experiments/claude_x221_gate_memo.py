"""X221: v7k14's new clock-edge sources: the gates' cost, and content-keyed memos (v7k14m).

X214: complete_q4_12 (both forms) and exact4_sat_84 are certified by v7k14 at 9.59-9.62 s and wphp_subset_sat_5_4 at
9.72 s (v7j: 8.4-9.6 s). Stage profile (this module's `profile`): v7k14 runs six gates before v7j's stages (family 0.2-0.4 s,
hall 0.06-0.16 s, drop_pred 0.1 s, ordering 0.07-0.15 s, sat_shape 0.02 s, transcript 0.27 s: ~1.1 s on these sources),
then v7j's p0 / prefilter / w8 / v67 / cdcl exactly as in v7j. The family gate's W84.pigeon_family / X56.p0 /
X60.holes_of are recomputed later by v7j's own stages on a different CNF list (X191's memo is keyed by object identity).
v7k14m = v7k14 with content-keyed memos (the same list contents -> the same result object) for W84.pigeon_family, X56.p0
and X60.holes_of installed at worker start, so v7j's stages reuse the gate's work. The memos return exactly what the
functions return (deterministic in the clause list), so routes and certificates are unchanged.
Measured: per-stage CPU of v7k14m vs v7k14 vs v7j on the four sources and on X214's ten costliest gate sources, three
runs each; the clock margin.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x221_gate_memo run W6DIR WORK
  python3 -m experiments.claude_x221_gate_memo one CNF TRUTH OUTDIR NAME   (v7k14m worker)
Written by Opus (Claude Opus 5.5) for todo.md task X221.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics
import sys

OUT = Path('experiments/results/x221-gate-memo')
ARMS = {'v7k14m': 'experiments.claude_x221_gate_memo', 'v7k14': 'experiments.claude_x214_v7k14', 'v7j': 'experiments.claude_x125_policy_v7i'}


def install_memos():
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x56_p0_prefilter as X56
    import experiments.claude_x60_shape_classes as X60
    for mod, fn in ((W84, 'pigeon_family'), (X56, 'p0'), (X60, 'holes_of')):
        inner = getattr(mod, fn)
        memo = []

        def wrapped(c, inner=inner, memo=memo):
            for key, val in memo:
                if key is c or (len(key) == len(c) and key == c):
                    return val
            val = inner(c)
            memo.append((list(c), val))
            return val
        setattr(mod, fn, wrapped)


def worker(cnf_path, truth, outdir, name):
    install_memos()
    import experiments.claude_x214_v7k14 as X214
    X214.worker(cnf_path, truth, outdir, name)


def run(w6, work):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = {s['aliases'][0]['name']: s['id'] for s in json.loads((Path(w6) / 'sources.json').read_text())}
    gate = json.loads(Path('experiments/results/x214-v7k14/gate.json').read_text())
    names = ['complete_q4_12', 'complete_q4_renamed_12', 'exact4_sat_84', 'wphp_subset_sat_5_4'] + [g[1] for g in gate['top'][:10]]
    names = list(dict.fromkeys(names))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    jobs = [(nm, a, k) for nm in names for a in ARMS for k in range(3)]

    def go(j):
        nm, a, k = j
        r = V7J.call_full(ARMS[a], Path(w6) / 'src' / f'{srcs[nm]}.cnf', 'None', certs, f'{srcs[nm]}_{k}__{a}')
        return dict(name=nm, arm=a, rep=k, result=r['result'], route=r['route'], cpu=r['cpu'], stages=r['attempts'])
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(go, jobs))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = {}
    for nm in names:
        s[nm] = {}
        for a in ARMS:
            g = [r for r in rows if r['name'] == nm and r['arm'] == a]
            ok = [r['cpu'] for r in g if r['result'] == 'certified']
            st = {}
            for r in g:
                for x in r['stages']:
                    if x[2] is not None:
                        st.setdefault(x[0], []).append(x[2])
            s[nm][a] = dict(certified=len(ok), cpu_median=statistics.median(ok) if ok else None,
                            gates=round(sum(statistics.median(v) for k_, v in st.items() if k_.endswith('gate') or k_ in ('drop_pred_direct', 'ordering_detect')), 3),
                            stage_median={k_: round(statistics.median(v), 3) for k_, v in st.items()})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    for nm, v in s.items():
        print(nm, {a: (x['certified'], x['cpu_median'], x['gates']) for a, x in v.items()})


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
