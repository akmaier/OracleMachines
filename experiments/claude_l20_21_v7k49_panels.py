"""L20-21: does v7k49's wdeg-first hall portfolio (K20-15) change any AS5 / AQ6 decision outside the 24 hall-gate sources?
v7k49 (experiments.claude_k20_15_v7k49) vs v7k45 (experiments.claude_y20_03_hall_nodecap), paired. FROZEN HERE BEFORE THE RUN.
Part A: AS5's 286 sources with T19-03's runner (as L20-01); Part B: AQ6's 134 with AR6's protocol (as L20-10). Replay
through K20-26's v26 / v11 dispatcher. Reported as those runners do: decided, stable gains / losses, unstable, wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_21_v7k49_panels AS5_WORK AQ6_WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-21.
"""
from pathlib import Path
import sys

ARMS = "ARMS = {'v7k49': 'experiments.claude_k20_15_v7k49', 'v7k45': 'experiments.claude_y20_03_hall_nodecap'}"


def _disp_replay(certs, tag, verifier=None):
    import json as _j
    c = Path(certs) / f'{tag}.cert.json'
    ver = 'verifier/verify_certificate_v26.py' if c.exists() and _j.loads(c.read_text()).get('format') == 'oracle-cert-26' else 'verifier/verify_certificate_v11.py'
    import experiments.claude_x207_replay_v8 as R8
    return R8.replay(certs, tag, verifier=ver)


def main(as5_work, aq6_work):
    sys.path.insert(0, 'verifier')
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/l20-21-v7k49/as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}", ARMS)
    s = s.replace("'v7k28'", "'v7k49'").replace("'v7k23'", "'v7k45'").replace("R.replay(", "_disp_replay(")
    g = {'__name__': 't03_for_l2021', '_disp_replay': _disp_replay}
    exec(compile(s, 't03_for_l2021', 'exec'), g)
    assert g['ARMS'] == {'v7k49': 'experiments.claude_k20_15_v7k49', 'v7k45': 'experiments.claude_y20_03_hall_nodecap'}, g['ARMS']
    Path('experiments/results/l20-21-v7k49/as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)
    s = Path('experiments/claude_ar6_v7k24.py').read_text()
    s = s.replace("experiments/results/ar6-v7k24", "experiments/results/l20-21-v7k49/aq6")
    s = s.replace("ARMS = {'v7k24': 'experiments.claude_ar6_v7k24', 'v7k23': 'experiments.claude_x257_cdcl_first'}", ARMS)
    s = s.replace("'v7k24'", "'v7k49'").replace("'v7k23'", "'v7k45'").replace("R.replay(", "_disp_replay(")
    g = {'__name__': 'ar6_for_l2021', '_disp_replay': _disp_replay}
    exec(compile(s, 'ar6_for_l2021', 'exec'), g)
    assert g['ARMS'] == {'v7k49': 'experiments.claude_k20_15_v7k49', 'v7k45': 'experiments.claude_y20_03_hall_nodecap'}, g['ARMS']
    Path('experiments/results/l20-21-v7k49/aq6').mkdir(parents=True, exist_ok=True)
    g['run'](aq6_work)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
