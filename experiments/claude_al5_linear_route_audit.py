"""AL5: complement audit of AK2's linear rule as a union route -- decides every XOR-chain source, declines quickly
everywhere else.

Route: AK2's frozen rule (experiments.claude_ak2_linear_chain: recognize + decide + v14 check / model evaluation) in one
10 s CPU slice (AK2.arm('linear', ..)).
Sources: AD4's 72 (AD4.build, renamed as in AD4) and AK2's 48 (AK2.build); and the 46 blinded sources of the other
families -- AH4 (8, Mycielski colouring), AI4 (12, van der Waerden), AJ4 (6), AK4 (8, queens colouring), AK12 (12,
graceful cycles) -- regenerated from their modules with their own blinding seeds (sha256 compared with each manifest).
Since the route only answers with a checked certificate and declines otherwise, a decline leaves the union's decision
unchanged; the audit reports route firings, correctness, and decline CPU (the time the union would lose per source).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al5_linear_route_audit
Written by Opus (Claude Opus 5.5) for todo.md task AL5.
"""
from collections import Counter
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path

OUT = Path('experiments/results/al5-linear-route-audit')


def other_sources():
    import experiments.claude_ac17_lineages as AC17
    fams = [('AH4', 'experiments.claude_ah4_mycielski', 'ah4', 'ah4-mycielski'),
            ('AI4', 'experiments.claude_ai4_van_der_waerden', 'ai4', 'ai4-van-der-waerden'),
            ('AJ4', 'experiments.claude_aj4_van_der_waerden', 'aj4', 'aj4-van-der-waerden'),
            ('AK4', 'experiments.claude_ak4_queens_colouring', 'ak4', 'ak4-queens-colouring'),
            ('AK12', 'experiments.claude_ak12_graceful_cycles', 'ak12', 'ak12-graceful-cycles')]
    out = []
    import importlib
    for fam, mod, tag, res in fams:
        M = importlib.import_module(mod)
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        for meta, cnf in M.instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.blind(cnf, f'{tag}:blind:{ch}')
            m = man[ch]
            out.append(dict(family=fam, name=m['name'], truth=m['truth'], manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'], cnf=b))
    return out


def run_xor(item):
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_ak2_linear_chain as AK2
    fam, it = item
    cnf = (AD4 if fam == 'AD4' else AK2).build(it)
    r, _ = AK2.arm('linear', cnf)
    return dict(family=fam, s=it['s'], d=it['d'], tag=it['tag'], truth=it['tag'] == 'sat', result=r['result'], cpu=r['cpu'])


def run_other(s):
    import experiments.claude_ak2_linear_chain as AK2
    r, _ = AK2.arm('linear', s['cnf'])
    return dict(family=s['family'], name=s['name'], truth=s['truth'], manifest_match=s['manifest_match'], result=r['result'],
                reason=r.get('reason'), cpu=r['cpu'])


def main():
    import experiments.claude_ad4_affine_chain as AD4
    import experiments.claude_ak2_linear_chain as AK2
    OUT.mkdir(parents=True, exist_ok=True)
    xor_items = [('AD4', it) for it in AD4.instances()] + [('AK2', it) for it in AK2.instances()]
    others = other_sources()
    with Pool(3) as pool:
        xr = pool.map(run_xor, xor_items, chunksize=1)
    orows = [run_other(s) for s in others]
    ok = lambda r: r['result'] == ('SAT' if r['truth'] else 'UNSAT')
    s = dict(load=os.getloadavg(),
             xor=dict(sources=len(xr), decided_correctly=sum(ok(r) for r in xr), wrong=sum(r['result'] in ('SAT', 'UNSAT') and not ok(r) for r in xr),
                      outcomes=dict(Counter(f"{r['family']}:{r['result']}" for r in xr)), max_cpu=max(r['cpu'] for r in xr)),
             other=dict(sources=len(orows), fired=sum(r['result'] in ('SAT', 'UNSAT') for r in orows),
                        manifest_match=all(r['manifest_match'] for r in orows),
                        reasons=dict(Counter(str(r['reason']) for r in orows)), max_decline_cpu=max(r['cpu'] for r in orows),
                        by_family={f: sum(r['family'] == f for r in orows) for f in ('AH4', 'AI4', 'AJ4', 'AK4', 'AK12')}))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in xr + orows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
