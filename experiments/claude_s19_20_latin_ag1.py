"""S19-20: which AG1 complement sources do the Latin (AS2 / AT8) and Graeco-Latin (AT2) routes touch? Both routes on
all 41 AG1 sources (regenerated W6 bytes, sha256 checked), each in a 10 s slice (AN8.slice_); fired / declined and CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_20_latin_ag1 SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task S19-20.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/s19-20-latin-ag1')


def main(scratch):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_as2_latin_route as AS2
    import experiments.claude_at2_graeco_route as AT2
    OUT.mkdir(parents=True, exist_ok=True)
    audit = {u['id'] for u in json.load(open('experiments/results/cnf-opus-dec16-noon/audit.json'))['partition']['w6_unresolved']}
    rows = []
    for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl'):
        r = json.loads(l)
        if r['id'] not in audit:
            continue
        raw = (Path(scratch) / 'w6' / 'src' / f"{r['id']}.cnf").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == r['sha256']
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        row = dict(id=r['id'], name=r['name'], truth=r['truth'])
        for nm, fn in (('latin', AS2.route), ('graeco', AT2.route)):
            res, cpu = AN8.slice_(fn, cnf)
            row[nm] = dict(result=res, cpu=round(cpu, 3))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(sources=len(rows), fired={nm: [(r['id'], r[nm]['result']) for r in rows if r[nm]['result'] in ('SAT', 'UNSAT')] for nm in ('latin', 'graeco')},
             results={nm: dict(Counter(str(r[nm]['result']) for r in rows)) for nm in ('latin', 'graeco')},
             cpu_max={nm: max(r[nm]['cpu'] for r in rows) for nm in ('latin', 'graeco')})
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
