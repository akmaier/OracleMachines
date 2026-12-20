"""L20-22: complete z3 logs for Y20-08's two 'unrepairable' sources 03259 and 02160 (their logs were read before z3's
flush, Z20-10), then K20-09's frozen driver (plain / unit-aware mapping, repair hook, tail closure, deletion-free fallback,
fresh v21 checks in separate processes). z3 runs in a subprocess (K20-08's z3 child: W20-04's settings), so each log is
complete and closed when read. OUT experiments/results/l20-22-complete-two.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_22_complete_two W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task L20-22.
"""
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/l20-22-complete-two')
IDS = ('03259', '02160')


def main(w6, work):
    sys.path.insert(0, 'verifier')
    work = Path(work)
    logs = work / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    z = {}
    for sid in IDS:
        d = logs / f'{sid}.drat'
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_k20_08_z3_complete', 'z3', str(Path(w6) / 'src' / f'{sid}.cnf'), str(d)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        z[sid] = dict(z3=ev[-1] if ev else dict(error=pr.stderr[-300:]), log_bytes=d.stat().st_size if d.exists() else None)
        print(json.dumps({sid: z[sid]}), flush=True)
    (OUT / 'z3.json').write_text(json.dumps(z, indent=1))
    import experiments.claude_k20_09_unit_map as K09
    K09.OUT = OUT
    K09.main(w6, str(work / 'repair'), f"{logs}:{','.join(IDS)}")


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
