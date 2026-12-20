"""L20-01: v7k53 (K20-26: linear_modq front route + v7k52 + v7k51 + v7k47) against v7k23 on AS5's 286 sources (T19-03's
runner, as Z20-01 used it), to check the December 20 chain for losses outside AQ6. FROZEN HERE BEFORE THE RUN.
T19-03's run() with ARMS = {v7k53, v7k23}, OUT experiments/results/l20-01-v7k53-as5, replay by verify_certificate_v26.py
for oracle-cert-26 files and verify_certificate_v11.py otherwise (K20-26's dispatcher, applied by patching T19-03's replay
call). Reported as T19-03 does: decided, stable gains / losses, unstable, wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_01_v7k53_as5 AS5_WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-01.
"""
from pathlib import Path
import sys


def main(as5_work):
    sys.path.insert(0, 'verifier')
    s = Path('experiments/claude_t19_03_v7k28_panel.py').read_text()
    s = s.replace("OUT = Path('experiments/results/t19-03-v7k28-panel')", "OUT = Path('experiments/results/l20-01-v7k53-as5')")
    s = s.replace("ARMS = {'v7k28': 'experiments.claude_s19_12_v7k28', 'v7k23': 'experiments.claude_x257_cdcl_first'}",
                  "ARMS = {'v7k53': 'experiments.claude_k20_26_v7k53', 'v7k23': 'experiments.claude_x257_cdcl_first'}")
    s = s.replace("'v7k28'", "'v7k53'")
    assert "R.replay(" in s
    s = s.replace("R.replay(", "_disp_replay(")
    g = {'__name__': 't03_for_l2001'}

    def _disp_replay(certs, tag, verifier=None):
        import json as _j
        c = Path(certs) / f'{tag}.cert.json'
        ver = 'verifier/verify_certificate_v26.py' if c.exists() and _j.loads(c.read_text()).get('format') == 'oracle-cert-26' else 'verifier/verify_certificate_v11.py'
        import experiments.claude_x207_replay_v8 as R8
        return R8.replay(certs, tag, verifier=ver)
    g['_disp_replay'] = _disp_replay
    exec(compile(s, 't03_for_l2001', 'exec'), g)
    assert g['ARMS']['v7k53'] == 'experiments.claude_k20_26_v7k53', g['ARMS']
    Path('experiments/results/l20-01-v7k53-as5').mkdir(parents=True, exist_ok=True)
    g['run'](as5_work)


if __name__ == '__main__':
    main(sys.argv[1])
