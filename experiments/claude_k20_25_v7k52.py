"""v7k52 (follow-up of K20-23 / K20-04, recorded under K20-23's lever): v7k51 (K20-05) with X257.threshold_3cnf made
cheap on inputs that cannot be threshold random 3-CNF. PROTOCOL FROZEN HERE BEFORE ANY RUN.
K20-23's profile: threshold_3cnf parses the whole file (0.3-0.4 s on 200k-300k clauses) only to test 'all clauses have
3 literals and clauses >= RATIO x variables', before v7k15 parses the same bytes again.
Change: threshold_3cnf first reads the first 2,000 clause lines; it returns False without a full parse if any of them
(a one-line clause ending in 0) does not have exactly 3 literals; otherwise it falls back to the original test (full
parse). Same answers on every input (a necessary condition). (A header-ratio check was dropped before the freeze: renamed
sources declare more variables in the header than they use, so it contradicted the full test on 18 of 500 W6 sources.)
Checked before the freeze: on all 3,500 W6 sources the quick test says 'not threshold' for 2,621 and never contradicts the
full test.
Panel: complete_n n = 17, 19, 20 (Y20-22), exact4 n = 641 (Y20-22), Langford n = 37, 38 (V20-20), the six U19-13 wphp
64-hole sources decided in Z20-19 (W6), three calls each, paired with v7k51; AQ6's 134 (AR6 protocol) paired with v7k51.
v11 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_k20_25_v7k52 run SCRATCH WORK AQ6_WORK
  python3 -m experiments.claude_k20_25_v7k52 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task K20-23 (lever follow-up).
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/k20-25-v7k52')
ARMS = {'v7k52': 'experiments.claude_k20_25_v7k52', 'v7k51': 'experiments.claude_k20_05_v7k51'}


def quick_not_threshold(path, ratio):
    with open(path, 'rb') as f:
        nv = nc = None
        seen = 0
        for ln in f:
            if ln.startswith(b'c') or not ln.strip():
                continue
            if ln.startswith(b'p'):
                continue
            toks = ln.split()
            if toks and toks[-1] == b'0' and len(toks) != 4:
                return True
            seen += 1
            if seen >= 2000:
                break
    return False


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    import experiments.claude_x257_cdcl_first as X257
    base = X257.threshold_3cnf
    X257.threshold_3cnf = lambda path: False if quick_not_threshold(path, X257.RATIO) else base(path)
    import experiments.claude_k20_05_v7k51 as K05
    K05.worker(cnf_path, truth, outdir, name)


def run(scratch, work, aq6_work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    S = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    srcs = []
    for m in json.loads(Path('experiments/results/y20-22-eo-scaling/manifest.json').read_text()):
        if (m['family'] == 'complete' and m['n'] in (17, 19, 20)) or (m['family'] == 'exact4' and m['n'] == 641):
            srcs.append((f"{m['family']}_{m['n']}", S / 'y2022' / 'src' / f"{m['name']}.cnf"))
    for m in json.loads(Path('experiments/results/v20-20-langford/manifest.json').read_text()):
        if m['n'] in (37, 38):
            srcs.append((f"langford_{m['n']}", S / 'v2020' / 'src' / f"{m['name']}.cnf"))
    for sid in ('02582', '02630', '02798', '02830', '02870', '02894'):
        srcs.append((f'w6_{sid}', S / 'w6' / 'src' / f'{sid}.cnf'))
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for k, (nm, p) in enumerate(srcs):
        for j in range(3):
            row = dict(name=nm, run=j)
            for a in (('v7k52', 'v7k51') if (k + j) % 2 == 0 else ('v7k51', 'v7k52')):
                tag = f'{nm}_{j}__{a}'
                load = round(os.getloadavg()[0], 2)
                r = AE6.call(ARMS[a], p, certs, tag)
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                row[a] = dict(load=load, **r)
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'targets.json').write_text(json.dumps(dict(decided={a: sum(ok(r[a]) for r in rows) for a in ARMS}, calls=len(rows), rows=rows), indent=1))
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k52'").replace("experiments/results/ar6-v7k24", "experiments/results/k20-25-v7k52/aq6")
    src = src.replace("ARMS = {'v7k52': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k52': 'experiments.claude_k20_25_v7k52'")
    src = src.replace("'v7k23': 'experiments.claude_x257_cdcl_first'", "'v7k51': 'experiments.claude_k20_05_v7k51'").replace("'v7k23'", "'v7k51'")
    g = {'__name__': 'ar6_for_k2025'}
    exec(compile(src, 'ar6_for_k2025', 'exec'), g)
    assert g['ARMS'] == {'v7k52': 'experiments.claude_k20_25_v7k52', 'v7k51': 'experiments.claude_k20_05_v7k51'}, g['ARMS']
    Path('experiments/results/k20-25-v7k52/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        sys.path.insert(0, 'verifier')
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        worker(*sys.argv[2:6])
