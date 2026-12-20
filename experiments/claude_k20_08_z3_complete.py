"""K20-08: complete z3 logs for 03117 and 02780 (W20-04 inconclusive: its log was read before z3 flushed it; 02780 was
never attempted). FROZEN HERE BEFORE THE RUN.
Step 1 (log): z3 (python API, SolverFor('QF_FD'), from_file, sat.drat.file -- W20-04's settings) runs in a SEPARATE
process per source, so the DRAT file is complete and closed when the process exits; z3 verdict / CPU recorded.
Step 2 (repair): Z20-09's complete-log driver (experiments.claude_z20_09_complete_logs.main, W20-04's post-z3 code
unchanged, caps 200 repairs / 2 h CPU) on the directory holding the two logs, OUT redirected to
experiments/results/k20-08-z3-complete. If the driver stalls on a lemma not implied by the present clauses, the log is
replayed once more without deletion steps by v21's check_drup (Z20-09's follow-up), in-process, and reported separately.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_08_z3_complete W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task K20-08.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/k20-08-z3-complete')
IDS = ('02780', '03117')


def z3_child(cnf, drat):
    import z3
    z3.set_param('sat.drat.file', drat)
    s = z3.SolverFor('QF_FD')
    s.from_file(cnf)
    t = time.process_time()
    r = s.check()
    print(json.dumps(dict(z3=str(r), cpu=round(time.process_time() - t, 1))), flush=True)


def main(w6, work):
    work = Path(work)
    logs = work / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for sid in IDS:
        d = logs / f'{sid}.drat'
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_k20_08_z3_complete', 'z3', str(Path(w6) / 'src' / f'{sid}.cnf'), str(d)],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        res[sid] = dict(z3_child=ev[-1] if ev else dict(error=pr.stderr[-300:]), log_bytes=d.stat().st_size if d.exists() else None)
        print(json.dumps({sid: res[sid]}), flush=True)
    (OUT / 'z3.json').write_text(json.dumps(res, indent=1))
    import experiments.claude_z20_09_complete_logs as Z09
    Z09.OUT = OUT
    Z09.main(w6, str(work / 'repair'), str(logs))


if __name__ == '__main__':
    if sys.argv[1] == 'z3':
        z3_child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
