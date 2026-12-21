"""D21-04: consumers of K20-22's checker timer (claude_k20_22_replay_cpu.replay, two process-wide RUSAGE_CHILDREN
readings around the checker), traced through wrappers and exec'd copies, with exposure separated from proven
contamination. FROZEN HERE BEFORE THE RE-MEASUREMENT.
Trace (PATHS below): every experiments/*.py that references the helper's module directly, through K22.call, through
K20-26's dispatcher (claude_k20_26_rereplay.disp, "RR.disp") or by exec'ing a module that does; revision = the commit
adding the file; overlap = whether threads of ONE parent process run checker intervals while other children of that
parent (workers or checkers) can be reaped (ThreadPoolExecutor(3) around K22.call / RR.disp). Paths that look related
but use x207_replay_v8.replay (no timer: L20-01, L20-21, T19-03 / AR6 harnesses, L20-08's panels, K20-26's AQ6 part)
are listed as not exposed. Worker CPU is the worker's own process_time (AE6.call), never the helper's reading, so only
checker_cpu and the fields computed from it (total, fits_10s) are exposed.
Re-measurement (diagnostic only; no historical field is edited and no count is restored): each retained witness is
re-checked serially with D21-03's replay_isolated (os.wait4 per-child rusage; same verifier as recorded, v11), and the
recorded checker_cpu compared with it.
  overlapping  K20-22 y2018 (200 calls, ThreadPoolExecutor(3), all 200 witnesses retained in SCRATCH/k2022/y2018);
  serial ctrl  K20-21 (12 calls, one at a time, at load ~24 like y2018; witnesses in SCRATCH/k2021).
The serial control's largest ratio recorded / now (load inflation, no sibling) sets the bound: a y2018 row is PROVEN
contaminated when recorded > R_ctrl * now + 0.05 s and recorded - now > 0.1 s, where R_ctrl is the control's maximum
ratio; otherwise it is exposure only. Witness integrity: file mtimes must precede the producing commit's next file
change, and K20-21's recorded witness_sha256 must match.
Run from the repository root: python3 -m experiments.claude_d21_04_timer_trace SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task D21-04.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/d21-04-timer-trace')

PATHS = [
    # module, how it reaches the timer, overlap, results, doc
    ('claude_k20_22_replay_cpu', 'defines replay(); call() = AE6.call then replay', 'r1901 serial; y2018 ThreadPoolExecutor(3)',
     'experiments/results/k20-22-replay-cpu/run.json', 'research/opus-results/2026-12-20-K20-22-replay-cpu.md'),
    ('claude_k20_20_exit_records', 'K22.replay', 'serial', 'experiments/results/k20-20-exit-records/', None),
    ('claude_k20_21_r1908_fresh', 'K22.call', 'serial', 'experiments/results/k20-21-r1908-fresh/run.json', None),
    ('claude_k20_24_sixty', 'K22.call', 'ThreadPoolExecutor(3)', 'experiments/results/k20-24-sixty/run.json', None),
    ('claude_k20_26_rereplay', 'disp() -> K22.replay (v26 / v11)', 'serial (re-replay after the run)', 'experiments/results/k20-26-v7k53/', None),
    ('claude_k20_26_v7k53', 'K22.replay on its own Tseitin part; AQ6 part via exec of AR6 (R8, no timer)', 'serial', 'experiments/results/k20-26-v7k53/', None),
    ('claude_l20_02_tseitin_edge53', 'K22.replay', 'serial', 'experiments/results/l20-02-tseitin-edge53/', None),
    ('claude_l20_20_skyscrapers10', 'K22.call (after exec of R19-08 for generation)', 'serial', 'experiments/results/l20-20-skyscrapers10/', None),
    ('claude_l20_24_v7k54_w6', 'RR.disp', 'ThreadPoolExecutor(3)', 'experiments/results/l20-24-v7k54-w6/', None),
    ('claude_l20_25_v7k55_w6', 'exec of L20-24 run body -> RR.disp', 'ThreadPoolExecutor(3)', 'experiments/results/l20-25-v7k55-w6/', None),
    ('claude_l20_26_v7k55_paired', 'RR.disp', 'ThreadPoolExecutor(3)', 'experiments/results/l20-26-v7k55-paired/', None),
    ('claude_l20_05_v7k56', 'exec of L20-26 -> RR.disp', 'ThreadPoolExecutor(3)', 'experiments/results/l20-05-v7k56/', None),
    ('claude_l20_01_v7k53_as5', 'x207_replay_v8.replay (dispatcher, no timer)', 'n/a', 'experiments/results/l20-01-v7k53-as5/', None),
    ('claude_l20_21_v7k49_panels', 'x207_replay_v8.replay (dispatcher, no timer)', 'n/a', 'experiments/results/l20-21-v7k49/', None),
    ('claude_l20_08_v7k58', 'x207_replay_v8.replay (Part A, AR6 / T19-03 exec); imports L20-05 only for its parse cache', 'n/a',
     'experiments/results/l20-08-v7k58/', None),
]


def remeasure(certs, tags):
    import experiments.claude_d21_03_child_cpu as D03
    out = {}
    for t in tags:
        v, cpu, _ = D03.replay_isolated(certs, t)
        out[t] = (v, cpu)
    return out


def main(scratch):
    S = Path(scratch)
    import subprocess
    rev = lambda m: subprocess.run(['git', 'log', '--format=%h %cI', '--diff-filter=A', '--', f'experiments/{m}.py'],
                                   capture_output=True, text=True).stdout.split('\n')[-2:][0].split() or [None, None]
    trace = []
    for m, how, ov, res, doc in PATHS:
        h = rev(m)
        trace.append(dict(module=m, added=h[0], added_at=h[1] if len(h) > 1 else None, reaches_timer=how, overlap=ov,
                          exposed=ov not in ('n/a',) and 'ThreadPoolExecutor' in ov, results=res, results_exist=Path(res).exists(), doc=doc))
    OUT.mkdir(parents=True, exist_ok=True)

    # serial control: K20-21
    k21 = json.loads(Path('experiments/results/k20-21-r1908-fresh/run.json').read_text())['rows']
    ctrl = []
    for r in k21:
        if r.get('checker_cpu') is None:
            continue
        tag = f"{r['name']}_{r['run']}"
        w = S / 'k2021' / f"{tag}.{'model' if r['replay'].startswith('model') else 'cert'}.json"   # fixed after the first run (looked for models only)
        intact = w.exists() and sha256(w.read_bytes()).hexdigest() == r.get('witness_sha256')
        v, cpu = remeasure(S / 'k2021', [tag])[tag] if intact else (None, None)
        ctrl.append(dict(tag=tag, recorded=r['checker_cpu'], recorded_load=r['load'], now=cpu, verdict=v, intact=intact,
                         ratio=round(r['checker_cpu'] / cpu, 3) if cpu else None))
    rc = max(c['ratio'] for c in ctrl if c['ratio'])

    # overlapping: K20-22 y2018
    y = json.loads(Path('experiments/results/k20-22-replay-cpu/run.json').read_text())['y2018']['rows']
    d = S / 'k2022' / 'y2018'
    commit_t = int(subprocess.run(['git', 'log', '-1', '--format=%ct', '--', 'experiments/results/k20-22-replay-cpu/run.json'],
                                  capture_output=True, text=True).stdout.strip())
    rows = []
    for r in y:
        if r.get('checker_cpu') is None:
            continue
        files = [p for p in d.glob(f"{r['id']}.*")]
        newest = max(p.stat().st_mtime for p in files) if files else None
        v, cpu = remeasure(d, [r['id']])[r['id']]
        proven = cpu is not None and r['checker_cpu'] > rc * cpu + 0.05 and r['checker_cpu'] - cpu > 0.1
        rows.append(dict(id=r['id'], kind=r['replay'].split(':')[0], recorded=r['checker_cpu'], now=cpu, verdict_now=v,
                         recorded_load=r['load'], worker_cpu=r['cpu'], witness_before_commit=newest is not None and newest <= commit_t,
                         excess=round(r['checker_cpu'] - cpu, 3) if cpu is not None else None, proven=proven,
                         recorded_fits=r['fits_10s'], fits_with_now=round(r['cpu'] + cpu, 3) <= 10.0 if cpu is not None else None))
    prov = [x for x in rows if x['proven']]
    out = dict(load_now=round(os.getloadavg()[0], 1), trace=trace,
               control=dict(rows=ctrl, max_ratio=rc), y2018=dict(
                   n=len(rows), proven_contaminated=len(prov), exposure_only=len(rows) - len(prov),
                   proven_ids=[x['id'] for x in prov], proven_excess_total=round(sum(x['excess'] for x in prov), 3),
                   all_witnesses_before_commit=all(x['witness_before_commit'] for x in rows),
                   verdicts_now=sorted({x['verdict_now'] for x in rows}),
                   recorded_fits=sum(x['recorded_fits'] for x in rows), fits_with_now=sum(bool(x['fits_with_now']) for x in rows),
                   rows=rows))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(dict(control_max_ratio=rc, **{k: v for k, v in out['y2018'].items() if k != 'rows'})))


if __name__ == '__main__':
    main(*sys.argv[1:])
