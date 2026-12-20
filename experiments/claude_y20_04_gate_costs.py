"""Y20-04 / Y20-14, step 1: the decline cost of every December front gate on AS5's 286 sources.
Gates (as v7k38 + v7k40 call them): costas (AQ9, 2 s), nonogram (AR8, 3 s), latin (AS2, 3 s), golomb (V20-01, 4 s),
graeco (U19-23, 6 s) through T19-04's gate(), and mycielski (W20-08's myc_gate, 8 s). Each gate alone on each source in
its own process (child: modules imported first, then the gate's CPU on the source measured, outcome fired / declined),
three processes at a time. Reported per gate: fired count, decline CPU (mean, median, p90, max) and the sources where a
decline costs more than 1 s -- the table that fixes a gate order by decline cost (step 2, frozen separately).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_04_gate_costs AS5_WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks Y20-04 and Y20-14.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-04-gate-costs')
GATES = {'costas': ('experiments.claude_aq9_costas_route', 2.0), 'nonogram': ('experiments.claude_ar8_nonogram_route', 3.0),
         'latin': ('experiments.claude_as2_latin_route', 3.0), 'golomb': ('experiments.claude_v20_01_v7k36', 4.0),
         'graeco': ('experiments.claude_u19_23_v7k35', 6.0), 'mycielski': (None, 8.0)}


def child(gate, path, work):
    sys.path.insert(0, 'verifier')
    import io
    import contextlib
    import experiments.claude_t19_04_v7k30 as T04
    import experiments.claude_w20_08_v7k40 as W08
    import importlib
    import verify_model  # noqa: F401  (imported by the gates; loaded before timing)
    if gate != 'mycielski':
        importlib.import_module(GATES[gate][0])
    else:
        import experiments.claude_v20_07_constructive_hints  # noqa: F401
        import experiments.claude_v20_23_m9_six  # noqa: F401
    buf = io.StringIO()
    t = time.process_time()
    with contextlib.redirect_stdout(buf):
        if gate == 'mycielski':
            fired = W08.myc_gate(path, work, 'g')
        else:
            mod, sl = GATES[gate]
            fired = T04.gate(gate, mod, sl, path, work, 'g')
    print(json.dumps(dict(fired=bool(fired), cpu=round(time.process_time() - t, 3))))


def main(as5, work):
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = sorted((Path(as5) / 'src').glob('*.cnf'))
    jobs = [(g, p) for p in srcs for g in GATES]

    def one(job):
        g, p = job
        wd = Path(work) / f'{g}_{p.stem}'
        wd.mkdir(parents=True, exist_ok=True)
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_04_gate_costs', 'child', g, str(p), str(wd)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{"fired"')]
        return dict(gate=g, source=p.stem, **(ev[-1] if ev else dict(fired=None, cpu=None, err=pr.stderr[-120:])))
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, jobs))
    summ = {}
    for g in GATES:
        rs = [r for r in rows if r['gate'] == g]
        dec = sorted(r['cpu'] for r in rs if r['fired'] is False and r['cpu'] is not None)
        summ[g] = dict(fired=sum(1 for r in rs if r['fired']), declined=len(dec), errors=sum(1 for r in rs if r['fired'] is None),
                       decline_mean=round(statistics.mean(dec), 3) if dec else None, decline_median=round(statistics.median(dec), 3) if dec else None,
                       decline_p90=dec[int(0.9 * (len(dec) - 1))] if dec else None, decline_max=dec[-1] if dec else None,
                       over_1s=sum(1 for c in dec if c > 1.0))
    (OUT / 'run.json').write_text(json.dumps(dict(load=os.getloadavg(), summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(sys.argv[1], sys.argv[2])
