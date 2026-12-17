"""AP7: where the frozen union's 10 s go on AL4's Golomb m = 8, L = 33 (union timeout; plain V89 refutes it in 3.0 s and
its proof checks in 4.4 s, AM2). Runs the v7k23 worker (experiments.claude_x257_cdcl_first one ...) on AL4's blinded
source and keeps every event line it prints (AE6.call keeps only the final one): per gate / route the CPU used and the
cumulative clock.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap7_union_clock AL4_WORK OUTDIR
Written by Opus (Claude Opus 5.5) for todo.md task AP7.
"""
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/ap7-union-clock')


def main(work, outdir):
    man = json.loads(Path('experiments/results/al4-golomb/manifest.json').read_text())
    name = next(m['name'] for m in man if m['marks'] == 8 and m['length'] == 33)
    Path(outdir).mkdir(parents=True, exist_ok=True)
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x257_cdcl_first', 'one',
                         str(Path(work) / 'src' / f'{name}.cnf'), 'None', outdir, name], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(source=name, instance='AL4 Golomb m = 8, L = 33 (UNSAT)', exit_code=pr.returncode, events=ev), indent=1))
    for e in ev:
        print(json.dumps(e))


if __name__ == '__main__':
    main(*sys.argv[1:3])
