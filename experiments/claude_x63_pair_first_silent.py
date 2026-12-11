"""X63: pair-first must stay silent on UNSAT siblings (negative control, after X53 / X57).

Runs X57's first two stages only (sat-shape test, then X53 pair-first: seed
mode 'pair' 5.5 s, 'any' 1.0 s; no fallback), each input in a cold process
with RLIMIT_CPU = 10 s; any model would be checked by verify_model.
UNSAT inputs:
  capacity  tight siblings (m = k * n) with hole 0 encoded at most k - 1:
            total capacity k * n - 1 < m; six encodings (W69.ENC: sinz,
            totalizer, order, adder, bubble, commander), k = 2, 3,
            n = 16, 32 (24 inputs; these pass sat-shape by construction)
  x24       X24's 4 UNSAT perturbed siblings
  extra     tight siblings plus one extra pigeon clause (m = k * n + 1;
            six encodings, k = 2, n = 16) -- expected to fail sat-shape
Requirement: no model on any input. Reported: sat-shape pass, give-up CPU.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x63_pair_first_silent
Written by Opus (Claude Opus 5.5) for todo.md task X63.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_w6_cold_union as W6
import experiments.claude_w69_up_k_exclusive as W69

OUT = Path('experiments/results/x63-pair-first-silent')
ENCS = ('sinz', 'totalizer', 'order', 'adder', 'bubble', 'commander')


def sibling(k, n, enc, cap0, extra=0):
    m = k * n + extra
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    for j in range(n):
        raw += [tuple(c) for c in W69.ENC[enc]([x(i, j) for i in range(m)], cap0 if j == 0 else k, fresh)]
    return raw


def inputs():
    import experiments.claude_x24_oracle_matching as X24
    out = [('capacity', f'{e}_{k}_{n}', sibling(k, n, e, k - 1)) for e in ENCS for k in (2, 3) for n in (16, 32)]
    x24 = {(r['family'], r['n'], r['instance']): r['truth'] for r in json.load(open('experiments/results/x24-oracle-matching/run.json'))['rows']}
    out += [('x24', f'{f}_{n}_{nm}', cnf) for f, n, nm, cnf in X24.panel() if x24[(f, n, nm)] == 'UNSAT']
    out += [('extra', f'{e}_2_16', sibling(2, 16, e, 2, extra=1)) for e in ENCS]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    rows = []
    for cls, name, cnf in inputs():
        p = d / f'{cls}__{name}.cnf'
        p.write_bytes(W6.dimacs([list(c) for c in cnf]).encode())
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-c',
                             'import sys, experiments.claude_x63_pair_first_silent as X; X.stage(*sys.argv[1:])', str(p), str(d)],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(cls=cls, name=name, clauses=len(cnf), returncode=pr.returncode, events=ev,
                   sat_shape=next((e['result'] for e in ev if e.get('attempt') == 'sat_shape'), None),
                   model=any(e.get('result') in ('model_checked', 'model_rejected') for e in ev),
                   cpu=ev[-1]['cpu'] if ev else None)
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'events'}), flush=True)
    s = dict(n=len(rows), models=sum(r['model'] for r in rows),
             sat_shape_passed={c: sum(r['sat_shape'] == 'passed' for r in rows if r['cls'] == c) for c in ('capacity', 'x24', 'extra')},
             give_up_cpu=dict(Counter(round(r['cpu'] or 0) for r in rows if r['sat_shape'] == 'passed')),
             timeouts=sum(r['returncode'] in (-24, -9) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


def stage(cnf_path, outdir):
    import hashlib
    import random
    import resource
    import time
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x53_pair_first_revise as X53
    import experiments.claude_x57_pair_first_route as X57
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    ok = X57.sat_shape(cnf)
    say(attempt='sat_shape', result='passed' if ok else 'declined')
    if not ok:
        return
    for mode, sl in (('pair', 5.5), ('any', 1.0)):
        X53.SEED_MODE = mode
        try:
            model = V93.run_slice(lambda: X53.solve(cnf, Counter(), random.Random(57)), sl)
        except (V93.Slice, TimeoutError):
            model = None
        if model is None:
            say(attempt=mode, result='none')
            continue
        p = Path(outdir) / (Path(cnf_path).stem + '.model.json')
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                     true=sorted(v for v, b in model.items() if b))))
        okm, why = VM.verify(p)
        say(attempt=mode, result='model_checked' if okm else 'model_rejected', reason=why)
        return


if __name__ == '__main__':
    main()
