"""Y20-05 / Y20-23: does v7k40 (W20-08: v7k23 + the Mycielski UNSAT gate with embedded-subgraph selection) fire on, or
lose anything on, the historical panels? PROTOCOL FROZEN HERE BEFORE ANY RUN.
Part A: AR6's protocol on AQ6's 134 sources (AR6's WORK/src), v7k40 vs v7k23 (as U19-22 / V20-01).
Part B: AS5's 286-source panel with T19-03's runner (as U19-06 / V20-19), v7k40 vs v7k23. AS5's panel includes AN8's
families (AH4 / AK4 Mycielski members among them), so it doubles as Y20-05's historical-panel test.
Both: alternating order, changed rows repeated twice per arm, replay by verify_certificate_v13_hints.py (13h certificates;
every other format delegated by it to v13 and down to v11).
Prediction: the gate fires only on Mycielski colouring members (AH4 / AK4 families), no stable loss (the gate's decline
is a fast structure test), 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_23_v7k40_panels A_WORK AS5_WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks Y20-05 and Y20-23.
"""
from pathlib import Path
import sys


def run(a_work, as5_work):
    src = Path('experiments/claude_ar6_v7k24.py').read_text()
    src = src.replace("'v7k24'", "'v7k40'").replace("experiments/results/ar6-v7k24", "experiments/results/y20-23-v7k40/aq6")
    src = src.replace("ARMS = {'v7k40': 'experiments.claude_ar6_v7k24'", "ARMS = {'v7k40': 'experiments.claude_w20_08_v7k40'")
    src = src.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 'ar6_for_y2023'}
    exec(compile(src, 'ar6_for_y2023', 'exec'), g)
    assert g['ARMS']['v7k40'] == 'experiments.claude_w20_08_v7k40', g['ARMS']
    Path('experiments/results/y20-23-v7k40/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](a_work)
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/y20-23-v7k40/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k40': 'experiments.claude_w20_08_v7k40', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k40'").replace("== 'costas'", "== 'mycielski'")
    s = s.replace("verifier/verify_certificate_v11.py", "verifier/verify_certificate_v13_hints.py")
    g = {'__name__': 't03_for_y2023'}
    exec(compile(s, 't03_for_y2023', 'exec'), g)
    assert g['ARMS']['v7k40'] == 'experiments.claude_w20_08_v7k40', g['ARMS']
    Path('experiments/results/y20-23-v7k40/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    run(sys.argv[1], sys.argv[2])
