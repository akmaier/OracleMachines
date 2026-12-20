"""Y20-09: does z3 with some in-processing disabled emit a complete DRAT log on 03161 (V20-03: z3's default log has a
lemma that is neither RUP nor RAT at step 141,015)?
Hypothesis (from the source): under QF_FD z3 recognises cardinality constraints in the CNF and reasons with them natively
(sat.cardinality.solver, sat.pb.solver), steps that DRAT cannot express. Variants, each a fresh process with z3 5.5's
SolverFor('QF_FD'), from_file, sat.drat.file, 1,800 s timeout:
  card_off      sat.cardinality.solver=false
  card_off_pre  + sat.elim_vars=false, sat.probing=false, sat.subsumption=false
  pb_solver     sat.pb.solver='solver' (clauses only) + card_off_pre
Per variant: verdict, z3 CPU, log size; the log mapped to the source (03161: identity over the deduplicated source, as
V20-03 -- checked here by iso) and checked by verifier v21 (DRUP, deletions honoured), unrepaired; the first failing step
and its kind if rejected.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_09_z3_settings W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-09.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-09-z3-settings')
VARIANTS = {'card_off': {'sat.cardinality.solver': False},
            'card_off_pre': {'sat.cardinality.solver': False, 'sat.elim_vars': False, 'sat.probing': False, 'sat.subsumption': False},
            'pb_solver': {'sat.cardinality.solver': False, 'sat.elim_vars': False, 'sat.probing': False, 'sat.subsumption': False, 'sat.pb.solver': 'solver'}}


def child(src, work, variant):
    import z3
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_u19_21_c7_z3_bve as U
    raw = Path(src).read_bytes()
    cnf = [tuple(sorted(c)) for c in VM.read_dimacs(raw)]
    drat = Path(work) / f'{variant}.drat'
    for k, v in VARIANTS[variant].items():
        z3.set_param(k, v)
    z3.set_param('sat.drat.file', str(drat))
    s = z3.SolverFor('QF_FD')
    s.set('timeout', 1800 * 1000)
    s.from_file(src)
    t = time.process_time()
    r = s.check()
    out = dict(variant=variant, z3=str(r), z3_cpu=round(time.process_time() - t, 1), log_bytes=drat.stat().st_size if drat.exists() else None)
    if r == z3.unsat:
        steps, inputs = [], []
        for ln in open(drat):
            p = ln.split()
            if not p:
                continue
            if p[0] == 'i':
                inputs.append([int(x) for x in p[1:-1]])
            elif p[0] == 'd':
                steps.append(('d', [int(x) for x in p[1:-1]]))
            else:
                steps.append(('a', [int(x) for x in p[:-1]]))
        ded = [list(c) for c in dict.fromkeys(cnf)]
        pi = U.iso(ded, inputs)
        out.update(inputs=len(inputs), iso=pi is not None, additions=sum(k == 'a' for k, _ in steps), deletions=sum(k == 'd' for k, _ in steps),
                   ends_with_empty=bool(steps) and steps[-1] == ('a', []))
        if pi is not None:
            m = lambda c: [pi[abs(l)] * (1 if l > 0 else -1) for l in c]
            name = f'z{variant}'
            (Path(work) / f'{name}.cnf').write_bytes(raw)
            (Path(work) / f'{name}.drup').write_text(''.join(('d ' if k == 'd' else '') + ' '.join(map(str, m(c) + [0])) + '\n' for k, c in steps))
            (Path(work) / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-21', kind='drup', cnf_sha256=hashlib.sha256(raw).hexdigest(), proof=f'{name}.drup')))
            t = time.time()
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v21.py', str(Path(work) / f'{name}.cert.json')], capture_output=True, text=True)
            info = json.loads(v.stdout.strip().splitlines()[-1]) if v.stdout.strip() else dict(verified=False, reason=v.stderr[-200:])
            out['v21'] = dict(verified=info['verified'], reason=info['reason'], wall=round(time.time() - t, 1))
    try:
        drat.unlink()
    except OSError:
        pass
    print(json.dumps(out), flush=True)


def main(w6, work):
    Path(work).mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    src = str(Path(w6) / 'src' / '03161.cnf')
    rows = []
    for v in VARIANTS:
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_y20_09_z3_settings', 'child', src, work, v], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        rows.append(dict(load=round(os.getloadavg()[0], 1), **(ev[-1] if ev else dict(variant=v, error=pr.stderr[-300:]))))
        print(json.dumps(rows[-1]), flush=True)
        (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(sys.argv[1], sys.argv[2])
