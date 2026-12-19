"""D17-P13 (A-C): the ac16-ordered-cells panel. A: AC16.items rebuilt from the regenerated W6 bytes (SCRATCH/w6) and
AC16's generators (AB3 adder chains, AC4 mixed chains); byte and clause counts of every one of the 3,576 items compared
with AC16's ledger; collisions listed. B: cells and decisions reconciled from the ledger. C: AC16 emits no files; for the
first and last decided source in hash order per verdict in cells C2, C3 and C4 the decide stage's witness is extracted
(C2 / C4 as R19-04; C3: X192's ordering certificate as oracle-cert-10) and checked in a separate process (verify_model,
verifier/verify_certificate_v11.py for rup, verifier/verify_certificate_v10.py for ordering). C0, C1 and C5 return no
witness object (C1's SAT branch and C5's check return booleans), which is recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_p13_ac16 SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-P13.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/d17-p13-ac16')


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_ac16_ordered_cells as AC16
    import experiments.claude_x150_adder_route as X150
    from experiments.claude_r19_batch1 import v11, vm, run
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    its = AC16.items(scratch / 'w6')
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ac16-ordered-cells/run.jsonl')}
    A, raws = [], {}
    for sid, path, hx, truth in its:
        raw = Path(path).read_bytes() if path else bytes.fromhex(hx)
        raws[sid] = raw
        r = led.get(sid)
        A.append(dict(id=sid, sha256=hashlib.sha256(raw).hexdigest(), in_ledger=r is not None,
                      bytes_match=r is not None and r['bytes'] == len(raw), clauses_match=r is not None and r['clauses'] == len(VM.read_dimacs(raw))))
    hs = Counter(a['sha256'] for a in A)
    Asum = dict(items=len(A), ledger_rows=len(led), in_ledger=sum(a['in_ledger'] for a in A), bytes_match=sum(a['bytes_match'] for a in A),
                clauses_match=sum(a['clauses_match'] for a in A), missing_from_items=sorted(set(led) - {a['id'] for a in A})[:10],
                collisions={h: [a['id'] for a in A if a['sha256'] == h] for h, c in hs.items() if c > 1})
    print(json.dumps(dict(Asum, collisions=len(Asum['collisions']))), flush=True)
    rows = list(led.values())
    B = dict(by_group={g: dict(Counter(r['cell'] for r in rows if r['id'].split(':')[0] == g)) for g in sorted({r['id'].split(':')[0] for r in rows})},
             decided={c: dict(Counter(f"{r.get('verdict')}/{r.get('checked')}" for r in rows if r['cell'] == c)) for c in ('C0', 'C1', 'C2', 'C3', 'C4', 'C5')},
             wrong=sum(1 for r in rows if r.get('verdict') in ('SAT', 'UNSAT') and r['truth'] in (True, False) and (r['verdict'] == 'SAT') != r['truth']))
    hsh = {a['id']: a['sha256'] for a in A}
    C = []
    for cell in ('C2', 'C3', 'C4'):
        for v in ('SAT', 'UNSAT'):
            g = sorted((r for r in rows if r['cell'] == cell and r.get('verdict') == v), key=lambda r: hsh[r['id']])
            for r in ([g[0], g[-1]] if len(g) > 1 else g):
                raw = raws[r['id']]
                h = hsh[r['id']]
                cnf = [tuple(c) for c in VM.read_dimacs(raw)]
                rec = AC16.tests(cnf, raw)[cell]()
                nm = r['id'].replace(':', '_')
                (work / f'{nm}.cnf').write_bytes(raw)
                if cell == 'C3':
                    import experiments.claude_x192_ordering_kind as X192
                    (work / f'{nm}.cert.json').write_text(json.dumps(dict(X192.cert_for(rec[0], rec[1], raw), format='oracle-cert-10')))
                    chk = run([sys.executable, 'verifier/verify_certificate_v10.py', str(work / f'{nm}.cert.json')])
                    w = 'ordering certificate'
                else:
                    if cell == 'C2':
                        s, t, R = rec
                        vv, ev, _ = X150.decide(s, t, R)
                        model, lines = (ev, None) if vv == 'SAT' else (None, ev)
                    else:
                        s, t, R, tv = rec
                        vv, ce, _ = X150.decide(s, t, R)
                        model = {abs(tv[x]): (val if tv[x] > 0 else not val) for x, val in ce.items() if x in tv} if vv == 'SAT' else None
                        lines = None if vv == 'SAT' else [[tv[abs(l)] * (1 if l > 0 else -1) for l in ln] for ln in ce]
                    if vv == 'SAT':
                        (work / f'{nm}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(x for x, b in model.items() if b))))
                        chk, w = vm(work / f'{nm}.model.json'), 'model'
                    else:
                        (work / f'{nm}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in lines))
                        (work / f'{nm}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h, kind='rup', proof=f'{nm}.rup')))
                        chk, w = v11(work / f'{nm}.cert.json'), f'rup ({len(lines)} lines)'
                C.append(dict(cell=cell, verdict=v, id=r['id'], sha256=h, witness=w, **chk))
                print(json.dumps(C[-1]), flush=True)
    res = dict(A=Asum, B=B, C=C, no_witness_object=['C0', 'C1', 'C5'])
    (OUT / 'summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(dict(B=B), indent=1)[:1500])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
