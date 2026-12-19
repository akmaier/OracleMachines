"""U19-09: at which CDCL-first slice (4, 6, 8 s) does AL4 m = 8 (AR6 source 94ce86375015db6c) decide under one 10 s
clock? PROTOCOL FROZEN HERE BEFORE ANY RUN. Arm: v7k27 (AT6) with both CDCL-first slices (X201.CDCL_SLICE and AR6's
plan step) set to U19_09_SLICE seconds (this module's worker, as T19-16's), three calls per slice, v11 replay,
per-call load recorded; and V89 alone on the source (no clock, 3 runs) for its CPU.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_u19_09_al4_slices run SRC_DIR WORK
  python3 -m experiments.claude_u19_09_al4_slices one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task U19-09.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-09-al4-slices')
NAME = '94ce86375015db6c'


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    sl = float(os.environ['U19_09_SLICE'])
    import experiments.claude_ar6_v7k24 as AR6
    import experiments.claude_x201_v7k12 as X201
    import experiments.claude_at6_v7k27 as AT6
    base = AR6.worker

    def ar6_worker(*a):
        X201.CDCL_SLICE = sl
        AR6.SLICE = sl
        return base(*a)
    AR6.worker = ar6_worker
    AR6.SLICE = sl
    AT6.worker(cnf_path, truth, outdir, name)


def run(src, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x207_replay_v8 as R
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    p = Path(src) / f'{NAME}.cnf'
    alone = []
    for j in range(3):
        cnf = [list(c) for c in VM.read_dimacs(p.read_bytes())]
        load = round(os.getloadavg()[0], 2)
        t = time.process_time()
        r = V89.cdcl(cnf, Counter())
        alone.append(dict(load=load, result=r[0], cpu=round(time.process_time() - t, 2)))
        print(json.dumps(dict(v89_alone=alone[-1])), flush=True)
    calls = {}
    for sl in (4, 6, 8):
        os.environ['U19_09_SLICE'] = str(sl)
        calls[sl] = []
        for j in range(3):
            tag = f'{NAME}_s{sl}_{j}'
            load = round(os.getloadavg()[0], 2)
            r = AE6.call('experiments.claude_u19_09_al4_slices', p, certs, tag)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
            calls[sl].append(dict(load=load, **r))
            print(json.dumps(dict(slice=sl, **calls[sl][-1])), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s = dict(source=NAME, v89_alone=alone, decided={sl: sum(ok(r) for r in calls[sl]) for sl in calls}, calls=calls, load_end=os.getloadavg())
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'calls'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        worker(*sys.argv[2:6])
