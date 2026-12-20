"""L20-03: does a linear_modq front (V110.find + v26) also beat the transcript routes on W6's mod-5 one-hot and parity
sources? Measurement, no union variant. Sources: the W6 sources L20-25's v7k55 run decided by transcript_onehot5 (16) and
transcript_parity (45), with that run's worker CPU as the reference. Per source, in its own process: V110.find(cnf, q)
for q = 5 (one-hot5 sources) or q = 2 (parity sources) with a 10 s CPU cap, then (if found) v26's check_linear_modq
in-process; CPU of each. Reported: found / verified counts, find + check CPU against the transcript route's worker CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_l20_03_modq_front W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task L20-03.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/l20-03-modq-front')


def child(path, q):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import verify_certificate_v26 as V26
    import experiments.claude_v110_random_3lin as V110
    import experiments.claude_v93_cdcl_slice as V93
    q = int(q)
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    cset = set(tuple(sorted(set(c))) for c in cnf)
    t = time.process_time()
    try:
        c = V93.run_slice(lambda: V110.find(cnf, q), 10.0)
    except V93.Slice:
        c = 'cap'
    find = round(time.process_time() - t, 3)
    out = dict(find=('capped' if c == 'cap' else 'none' if not c else 'found'), find_cpu=find)
    if c and c != 'cap':
        gi = {tuple(g): i for i, g in enumerate(c['groups'])}
        cert = dict(q=q, groups=c['groups'], vertices=[[[gi[tuple(g)] for g in gs], local] for gs, local in c['vertices']], terms=c['terms'])
        t = time.process_time()
        try:
            ok, why = V26.check_linear_modq(cset, cert)
        except Exception as e:
            ok, why = False, repr(e)[:80]
        out.update(verified=bool(ok), reason=why, check_cpu=round(time.process_time() - t, 3))
    print(json.dumps(out), flush=True)


def main(w6):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/l20-25-v7k55-w6/run.jsonl')]
    pick = [(r['id'], r['route'], r['cpu']) for r in rows if r.get('route') in ('transcript_onehot5', 'transcript_parity') and r['result'] == 'certified']
    res = []
    for sid, route, cpu in pick:
        q = 5 if route == 'transcript_onehot5' else 2
        pr = subprocess.run([sys.executable, '-m', 'experiments.claude_l20_03_modq_front', 'child', str(Path(w6) / 'src' / f'{sid}.cnf'), str(q)], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        row = dict(id=sid, route=route, q=q, union_cpu=cpu, **(ev[-1] if ev else dict(error=pr.stderr[-200:])))
        res.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1])
