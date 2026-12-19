"""R19-16: AT2's order-7 Graeco-Latin members. k = 0: the route's model (AT2: 34 s) written as oracle-model-1 for AS4's
blinded source and replayed by verify_model; k = 1: the route with a 3,600 s cap, model replayed if found.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_r19_16_graeco7 AS4WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task R19-16.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/r19-16-graeco7')


def main(as4, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_at2_graeco_route as AT2
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import vm
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['name']: m for m in json.loads(Path('experiments/results/as4-graeco-latin/manifest.json').read_text())}
    out = []
    for p in sorted(Path(as4, 'src').glob('*.cnf')):
        m = man[p.stem]
        if m['n'] != 7:
            continue
        raw = p.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        dec, _ = AT2.decode(cnf)
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: AT2.solve(dec), 3600.0)
        except V93.Slice:
            r = None
        cpu = round(time.process_time() - t, 1)
        row = dict(k=m['k'], name=p.stem, sha256=hashlib.sha256(raw).hexdigest(), cpu=cpu)
        if r and r[0] is not None:
            T = r[0]
            (work / f'{p.stem}.cnf').write_bytes(raw)
            (work / f'{p.stem}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=row['sha256'],
                                                                       true=sorted(abs(l) for l in dec[3] if (l in T) == (l > 0)))))
            row.update(result='SAT', nodes=r[1]['nodes'], verify_model=vm(work / f'{p.stem}.model.json'))
        else:
            row.update(result='timeout' if r is None else 'no solution')
        out.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
