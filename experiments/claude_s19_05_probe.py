"""S19-05: can the Latin route decide AS9's n = 11, k = 1 UNSAT member (37 cumulative reversals; AT1: undecided after
600 s) with a global step? Implemented as root failed-literal probing (singleton arc consistency: every open literal is
tentatively assigned; if propagation + arc consistency fail, it is falsified; to a fixpoint), switched on by
AS2.PROBE = True -- sound, so verdicts stay exact. The row's proposed all-different Hall check needs the row / value
families, which the route deliberately does not decode; probing subsumes Hall violations that arc consistency exposes
after one assignment. Measured: that source (600 s cap), and all of AT1's other 31 sources with probing on (verdicts must
equal AT1's).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_05_probe SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task S19-05.
"""
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/s19-05-probe')


def main(scratch):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_v93_cdcl_slice as V93
    AS2.PROBE = True
    OUT.mkdir(parents=True, exist_ok=True)
    at1 = json.loads(Path('experiments/results/at1-latin-complete/run.json').read_text())['rows']
    out = []
    for res_dir, d in (('as9-futoshiki-large', 'as9'), ('ar4-futoshiki', 'ar4')):
        for m in json.loads(Path(f'experiments/results/{res_dir}/manifest.json').read_text()):
            raw = (Path(scratch) / d / 'src' / f"{m['name']}.cnf").read_bytes()
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: AS2.route(cnf), 600.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None)
            verdict = 'SAT' if r[0] == 'SAT' else 'UNSAT' if isinstance(r[1], dict) and r[1].get('why') == 'no solution' else r[0]
            prev = next((x['verdict'] for x in at1 if x['set'] == res_dir and x['n'] == m['n'] and x['k'] == m['k'] and x['kind'] == m['kind']), None)
            out.append(dict(set=res_dir, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], verdict=verdict, at1=prev,
                            nodes=r[1].get('nodes') if isinstance(r[1], dict) else None, probes=r[1].get('probes') if isinstance(r[1], dict) else None,
                            cpu=round(time.process_time() - t, 2)))
            print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
