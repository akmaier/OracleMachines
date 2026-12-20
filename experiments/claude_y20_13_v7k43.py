"""Y20-13: a size-triggered Skyscraper gate (v7k43). PROTOCOL FROZEN HERE BEFORE ANY RUN.
V20-15 / W20-13: U19-24's Skyscraper route as a front gate certifies the n <= 7 SAT members fast but costs v7k23's
CDCL decisions on n = 8, 9 (they sit at 8.8-10 s). Trigger measured before the freeze on the 24 sources' DIMACS headers:
n <= 6 has <= 2,952 variables, n = 7 4,655, n = 8 6,912, n = 9 9,801.
v7k43 = v7k23 (experiments.claude_x257_cdcl_first) with the gate (V20-15's route wrapper, 3 s slice, SAT only) run only
when the header declares <= 5,000 variables; otherwise v7k23 unchanged (the header read is the only cost).
Part A: the 24 Skyscraper sources (V20-15's protocol: paired, alternating, repeats for changed rows, v11 replay).
Part B: AR6's protocol on AQ6's 134 (no loss elsewhere: other small sources pay the gate's decline).
Prediction: n <= 7 SAT members by the gate in < 3 s, n >= 8 as v7k23 (24 / 24 kept), no stable loss on AQ6; 0 wrong.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_y20_13_v7k43 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_y20_13_v7k43 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task Y20-13.
"""
from pathlib import Path
import sys

MAXV = 5000


def header_vars(path):
    with open(path) as f:
        for ln in f:
            if ln.startswith('p cnf'):
                return int(ln.split()[2])
    return None


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    nv = header_vars(cnf_path)
    if nv is not None and nv <= MAXV:
        import experiments.claude_t19_04_v7k30 as T04
        if T04.gate('skyscraper', 'experiments.claude_v20_15_v7k37', 3.0, cnf_path, outdir, name):
            return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    s = Path('experiments/claude_v20_15_v7k37.py').read_text()
    a, b = s.index('def run(scratch, work):'), s.index("if __name__ == '__main__':")
    body = s[a:b].replace("'v7k37'", "'v7k43'")
    g = {'__name__': 'v2015_for_y2013', 'OUT': Path('experiments/results/y20-13-v7k43'),
         'ARMS': {'v7k43': 'experiments.claude_y20_13_v7k43', 'v7k23': 'experiments.claude_x257_cdcl_first'}}
    exec(compile('import json\nimport os\nfrom pathlib import Path\nimport sys\n' + body, 'v2015_for_y2013', 'exec'), g)
    g['run'](scratch, work)
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k43'").replace("experiments/results/ar6-v7k24", "experiments/results/y20-13-v7k43/aq6")
    src = src.replace("ARMS = {'v7k43': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k43': 'experiments.claude_y20_13_v7k43'")
    g2 = {'__name__': 'ar6_for_y2013'}
    exec(compile(src, 'ar6_for_y2013', 'exec'), g2)
    assert g2['ARMS']['v7k43'] == 'experiments.claude_y20_13_v7k43', g2['ARMS']
    Path('experiments/results/y20-13-v7k43/aq6').mkdir(parents=True, exist_ok=True)
    g2['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
