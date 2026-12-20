"""Y20-20: does W20-08's Mycielski gate stay sound and well-behaved on perturbed Mycielski graphs?
GENERATOR AND PROTOCOL FROZEN HERE BEFORE ANY RUN; manifest written before the gate runs.
Panel: M_i (AH4.mycielski, i = 6, 7, 8) with k = i - 1 colours, perturbed by (seeded, random.Random('y20-20:' + tag)):
  add1 / add5    1 / 5 random non-edges added (still UNSAT: chi does not drop)
  del1 / del5    1 / 5 random edges deleted (truth by V89 with a 120 s cap; may become SAT)
  relabel        vertex labels permuted (the graph unchanged; UNSAT)
blinded as W20-08 (seed 'y20-20:blind:' + canonical hash).
Per source: W20-08's myc_gate (V20-23 recognition + V20-07 certificate + in-process v13_hints check) with a 60 s slice
instead of 8 s, outcome certified / declined (with the recogniser's reason) / error; every emitted certificate
re-checked by verify_certificate_v13_hints.py in a separate process; a certified source whose truth is SAT would be a
wrong answer (impossible if the checker is sound).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y20_20_myc_perturbed WORK
Written by Opus (Claude Opus 5.5) for todo.md task Y20-20.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/y20-20-myc-perturbed')


def perturb(n, E, tag):
    rng = random.Random(f'y20-20:{tag}')
    Es = sorted({tuple(sorted(e)) for e in E})
    kind = tag.split(':')[-1]
    if kind.startswith('add'):
        k = int(kind[3:])
        S = set(Es)
        while k:
            u, v = sorted(rng.sample(range(n), 2))
            if (u, v) not in S:
                S.add((u, v))
                k -= 1
        return n, sorted(S)
    if kind.startswith('del'):
        k = int(kind[3:])
        rm = set(rng.sample(range(len(Es)), k))
        return n, [e for j, e in enumerate(Es) if j not in rm]
    perm = list(range(n))
    rng.shuffle(perm)
    return n, sorted(tuple(sorted((perm[u], perm[v]))) for u, v in Es)


def main(work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_w20_08_v7k40 as W08
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man = []
    for i in (6, 7, 8):
        n, E = AH4.mycielski(i)
        for kind in ('add1', 'add5', 'del1', 'del5', 'relabel'):
            tag = f'M{i}:{kind}'
            n2, E2 = perturb(n, E, tag)
            cnf = AH4.colouring(n2, E2, i - 1)
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            raw = AC17.dimacs(AC17.blind(cnf, f'y20-20:blind:{ch}'))
            h = hashlib.sha256(raw).hexdigest()
            (work / 'src' / f'{h[:16]}.cnf').write_bytes(raw)
            truth = False
            if kind.startswith('del'):
                try:
                    r = V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf], Counter()), 120.0)
                    truth = r[0] == 'SAT'
                except V93.Slice:
                    truth = None
            man.append(dict(name=h[:16], sha256=h, tag=tag, i=i, k=i - 1, edges=len(E2), truth=truth))
            print(json.dumps(man[-1]), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))
    rows = []
    for m in man:
        p = work / 'src' / f"{m['name']}.cnf"
        t = time.process_time()
        try:
            ok = W08.myc_gate(p, work / 'certs', m['name'], slice_s=60.0)
            res = 'certified' if ok else 'declined'
        except Exception as e:
            res = f'error {type(e).__name__}: {str(e)[:80]}'
        row = dict(m, gate=res, cpu=round(time.process_time() - t, 2))
        if res == 'declined':
            import experiments.claude_v20_23_m9_six as V23
            b = [tuple(c) for c in VM.read_dimacs(p.read_bytes())]
            rec, why = V23.recognize_any(b)
            row['why'] = why if rec is None else 'recognized (certificate not built / not accepted)'
        if res == 'certified':
            v = subprocess.run([sys.executable, 'verifier/verify_certificate_v13_hints.py', str(work / 'certs' / f"{m['name']}.cert.json")], capture_output=True, text=True)
            row['replay'] = v.stdout.strip()[-60:]
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(sources=len(rows), outcomes=dict(Counter(r['gate'] for r in rows)),
             wrong=[r['name'] for r in rows if r['gate'] == 'certified' and r['truth'] is not False], rows=rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
