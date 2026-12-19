"""T19-04: a combined variant. PROTOCOL FROZEN HERE BEFORE ANY RUN.
v7k30 = v7k27 (AT6: CDCL-first slices with array checking, UP front check, fixed fall-through) with two front gates
ahead of it: AQ9 / AR2's Costas route (2 s slice; S19-12) and AR8 / AT12's nonogram route (3 s slice; S19-11); a gate's
SAT answer is written as a model, verified in-process by verify_model and reported as certified (route 'costas' /
'nonogram'); otherwise v7k27 runs.
Sources and protocol as AR6 (AQ6's 134 sources, AR6's WORK/src; one AE6.call per arm, alternating order, v11 replay,
changed decisions twice more per arm); v7k30 against v7k23.
Prediction: every stable gain of AS6 / AT6 (8) plus AR6's AP4 SAT pair and AO11's plain members (S19-12), no stable loss.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_t19_04_v7k30 run WORK
  python3 -m experiments.claude_t19_04_v7k30 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task T19-04.
"""
import hashlib
import json
from pathlib import Path
import sys
import time


def gate(name, mod_name, slice_s, cnf_path, outdir, tag):
    import importlib
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    M = importlib.import_module(mod_name)
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    M.LAST_MODEL = None
    try:
        r = V93.run_slice(lambda: M.route(cnf), slice_s)
    except (V93.Slice, Exception):
        r = None
    print(json.dumps(dict(attempt=name, result=r[0] if r else 'slice', cpu=round(time.process_time(), 3))), flush=True)
    if r and r[0] == 'SAT' and M.LAST_MODEL:
        out = Path(outdir)
        h = hashlib.sha256(raw).hexdigest()
        (out / f'{tag}.cnf').write_bytes(raw)
        p = out / f'{tag}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in M.LAST_MODEL.items() if b))))
        if VM.verify(p)[0]:
            print(json.dumps(dict(final='certified', route=name, answer=True, sha256=h, cpu=round(time.process_time(), 3))), flush=True)
            return True
    return False


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    if gate('costas', 'experiments.claude_aq9_costas_route', 2.0, cnf_path, outdir, name):
        return
    if gate('nonogram', 'experiments.claude_ar8_nonogram_route', 3.0, cnf_path, outdir, name):
        return
    import experiments.claude_at6_v7k27 as AT6
    AT6.worker(cnf_path, truth, outdir, name)


def run(work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k30'").replace("experiments/results/ar6-v7k24", "experiments/results/t19-04-v7k30")
    src = src.replace("ARMS = {'v7k30': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k30': 'experiments.claude_t19_04_v7k30'")
    g = {'__name__': 'ar6_for_t1904'}
    exec(compile(src, 'ar6_for_t1904', 'exec'), g)
    assert g['ARMS']['v7k30'] == 'experiments.claude_t19_04_v7k30', g['ARMS']
    g['run'](work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        worker(*sys.argv[2:6])
