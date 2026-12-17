"""AM12: a graceful-cycle SAT route -- AL10's recognizer plus AL3's alternating labelling as the model -- on AK12's six SAT
sources (n = 7, 8, 11, 12, 15, 16; C16 is the union's miss), each model checked clause by clause on the blinded bytes.
Route: recognize (AL10) -> n; if n = 0, 3 mod 4: labels f = AL3.graceful_labels(n) on the recognized cycle order
(vertex order[i] gets f[i]); model: the recognized x literal of (vertex, f) true and the other x literals of that vertex
false; the y literal of (edge i, |f[i] - f[i+1]|) true and the other y literals false; every other variable (none in
AK12's encoding) false. Checked on every clause; one 10 s CPU slice.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am12_graceful_sat_route
Written by Opus (Claude Opus 5.5) for todo.md task AM12.
"""
import hashlib
import json
import os
from pathlib import Path
import time

OUT = Path('experiments/results/am12-graceful-sat-route')


def route(cnf):
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_al3_constructive_sat as AL3
    rec, why = AL10.recognize(cnf)
    if rec is None:
        return 'declined', why
    n = rec['n']
    if n % 4 not in (0, 3):
        return 'declined', 'n = 1, 2 mod 4 (no graceful labelling)'
    f = AL3.graceful_labels(n)
    val = {}
    for (v, a), l in rec['xlit'].items():
        val[abs(l)] = (a == f[v]) == (l > 0)
    for (e, d), l in rec['ylit'].items():
        val[abs(l)] = (d == abs(f[e] - f[(e + 1) % n])) == (l > 0)
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return ('SAT' if ok else 'SAT_unchecked'), dict(labels=f)


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ak12_graceful_cycles as AK12
    import experiments.claude_v93_cdcl_slice as V93
    OUT.mkdir(parents=True, exist_ok=True)
    man = {m['canonical_sha256']: m for m in json.loads(Path('experiments/results/ak12-graceful-cycles/manifest.json').read_text())}
    rows = []
    for meta, cnf in AK12.instances():
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        b = AC17.blind(cnf, f'ak12:blind:{ch}')
        t = time.process_time()
        try:
            r = V93.run_slice(lambda: route(b), 10.0)
        except V93.Slice:
            r = None
        r = r or ('timeout', None)
        rows.append(dict(n=meta['n'], truth=meta['truth'], name=man[ch]['name'], manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == man[ch]['sha256'],
                         result=r[0], info=r[1], cpu=round(time.process_time() - t, 3)))
        print(json.dumps(rows[-1]), flush=True)
    s = dict(load=os.getloadavg(), sat_sources=sum(r['truth'] for r in rows), sat_decided=sum(r['result'] == 'SAT' for r in rows),
             wrong=sum(r['result'] == 'SAT' and not r['truth'] for r in rows), declined_unsat=sum(r['result'] == 'declined' and not r['truth'] for r in rows),
             max_sat_cpu=max(r['cpu'] for r in rows if r['result'] == 'SAT'))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
