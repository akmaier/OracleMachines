"""AM5: complement audit of AL10's parity route as a union member.
Sources (blinded, regenerated from their modules and seeds; sha256 compared with each manifest): AK12 (12), AH4 (8),
AI4 (12), AJ4 (6), AK4 (8), AL4 (10), and AK11's 20 random-graph colourings. The route (AL10.timed, one 10 s slice)
runs on each; the union's decision is the one recorded by that panel's frozen v7k23 run on the same bytes (eval.jsonl /
AK11's run.jsonl). Union + route = the route's checked UNSAT where it fires, else the union's decision (the route's
decline CPU is reported, the time the union would lose).
Prediction: declines on every non-graceful source in under 10 ms; changes only AK12's UNSAT decisions n = 9, 10, 13, 14.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_am5_parity_audit
Written by Opus (Claude Opus 5.5) for todo.md task AM5.
"""
import hashlib
import importlib
import json
import os
from pathlib import Path

OUT = Path('experiments/results/am5-parity-audit')
FAMS = [('AK12', 'experiments.claude_ak12_graceful_cycles', 'ak12', 'ak12-graceful-cycles'),
        ('AH4', 'experiments.claude_ah4_mycielski', 'ah4', 'ah4-mycielski'),
        ('AI4', 'experiments.claude_ai4_van_der_waerden', 'ai4', 'ai4-van-der-waerden'),
        ('AJ4', 'experiments.claude_aj4_van_der_waerden', 'aj4', 'aj4-van-der-waerden'),
        ('AK4', 'experiments.claude_ak4_queens_colouring', 'ak4', 'ak4-queens-colouring'),
        ('AL4', 'experiments.claude_al4_golomb', 'al4', 'al4-golomb')]


def main():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_ak11_route_audit as AK11
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    ok_union = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for fam, mod, tag, res in FAMS:
        M = importlib.import_module(mod)
        man = {m['canonical_sha256']: m for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text())}
        union = {r['name']: r for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl'))}
        for meta, cnf in M.instances():
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            b = AC17.blind(cnf, f'{tag}:blind:{ch}')
            m = man[ch]
            u = union[m['name']]
            r = AL10.timed(b)
            rows.append(dict(family=fam, name=m['name'], n=meta.get('n'), truth=m['truth'], manifest_match=hashlib.sha256(AC17.dimacs(b)).hexdigest() == m['sha256'],
                             route=r['result'], route_cpu=r['cpu'], union_decided=ok_union(u), union_answer=u['answer'] if ok_union(u) else None))
    for s in AK11.sources():
        if s['kind'] != 'random':
            continue
        r = AL10.timed([tuple(c) for c in VM.read_dimacs(s['raw'])])
        rows.append(dict(family='AK11', name=s['name'], truth=s['truth'], manifest_match=None, route=r['result'], route_cpu=r['cpu'],
                         union_decided=None, union_answer=None))
    for r in rows:
        fired = r['route'] == 'UNSAT'
        r['fired'] = fired
        r['changed'] = fired and not (r['union_decided'] and r['union_answer'] is False)
        r['wrong'] = fired and r['truth'] is True
    s = dict(load=os.getloadavg(), sources=len(rows), manifest_match=all(r['manifest_match'] in (True, None) for r in rows),
             fired={f: sum(r['fired'] for r in rows if r['family'] == f) for f in [x[0] for x in FAMS] + ['AK11']},
             changed=[(r['family'], r['name'], r.get('n')) for r in rows if r['changed']], wrong=sum(r['wrong'] for r in rows),
             max_decline_cpu_non_graceful=max(r['route_cpu'] for r in rows if r['family'] != 'AK12'),
             decline_reasons_non_graceful=sorted({str(r['route']) for r in rows if r['family'] != 'AK12'}))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
