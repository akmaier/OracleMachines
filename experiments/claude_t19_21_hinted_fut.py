"""T19-21: do hints speed up the checks of R19-10's 15 Futoshiki refutations? For each proof file written by R19-10
(R19WORK/fut_<name>.rup beside fut_<name>.cnf): AN6's hint_fast, then v13_hints.check_hinted, compared with v11's check
of the same unhinted certificate (separate process, CPU).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_21_hinted_fut R19WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-21.
"""
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-21-hinted-fut')


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_certificate_v13_hints as V13H
    import experiments.claude_an6_fast_hints as AN6
    from experiments.claude_r19_batch1 import v11
    work = Path(work)
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for c in sorted(work.glob('fut_*.cert.json')):
        nm = c.name[:-len('.cert.json')]
        cnf = [tuple(x) for x in VM.read_dimacs((work / f'{nm}.cnf').read_bytes())]
        proof = [[int(t) for t in ln.split()[:-1]] for ln in (work / f'{nm}.rup').read_text().splitlines() if ln.strip()]
        t = time.process_time()
        hp = AN6.hint_fast(cnf, [], proof)
        gen = time.process_time() - t
        t = time.process_time()
        ok, why = V13H.check_hinted(cnf, dict(defs=[], proof=hp))
        chk = time.process_time() - t
        out.append(dict(source=nm, lines=len(proof), hint_gen_cpu=round(gen, 3), hinted=[bool(ok), why], hinted_cpu=round(chk, 3), v11=v11(c)))
        print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
