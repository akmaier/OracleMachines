"""AT10: AS6's v7k26 on the untouched-family panels AQ4 (Skyscrapers n = 4-6), AR4 (Futoshiki n = 4-8) and AS4
(Graeco-Latin n = 2-7), paired against v7k23. PROTOCOL FROZEN HERE BEFORE ANY RUN.
Sources: the panels' frozen blinded sources (WORK/<aq4|ar4|as4>/src, checked against each panel's manifest sha256).
Arms: v7k26 (experiments.claude_as6_v7k26) and v7k23 (experiments.claude_x257_cdcl_first), one AE6.call each per
source, order alternating by source index; certified artifacts replayed by v11; rows whose decision differs between
the arms run twice more per arm. Reported per family: decisions per arm, stable gains / losses, wrong answers.
Prediction: no stable loss where v67 / probSAT decided.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_at10_v7k26_families SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task AT10.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/at10-v7k26-families')
ARMS = {'v7k26': 'experiments.claude_as6_v7k26', 'v7k23': 'experiments.claude_x257_cdcl_first'}
PANELS = (('AQ4', 'aq4', 'aq4-skyscrapers'), ('AR4', 'ar4', 'ar4-futoshiki'), ('AS4', 'as4', 'as4-graeco-latin'))


def main(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for fam, d, res in PANELS:
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            p = scratch / d / 'src' / f"{m['name']}.cnf"
            assert hashlib.sha256(p.read_bytes()).hexdigest() == m['sha256'], p
            items.append(dict(family=fam, name=m['name'], truth=m['truth'], n=m['n'], path=str(p)))

    def one_pair(k_it, tag=''):
        k, it = k_it
        row = dict(family=it['family'], name=it['name'], n=it['n'], truth=it['truth'], run=tag)
        for a in (('v7k26', 'v7k23') if k % 2 == 0 else ('v7k23', 'v7k26')):
            nm = f"{it['name']}{tag}__{a}"
            r = AE6.call(ARMS[a], Path(it['path']), certs, nm)
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        return row
    load0 = os.getloadavg()
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one_pair, enumerate(items)))
    ok = lambda r, a: r[a]['result'] == 'certified' and str(r[a].get('replay', '')).endswith('ok')
    changed = [(k, it) for k, (it, r) in enumerate(zip(items, rows)) if ok(r, 'v7k26') != ok(r, 'v7k23')]
    with ThreadPoolExecutor(3) as ex:
        rep = list(ex.map(lambda t: one_pair(*t), [((k + j + 1, it), f'_r{j}') for k, it in changed for j in range(2)]))
    stable = {}
    for k, it in changed:
        w = 'v7k26' if ok(rows[k], 'v7k26') else 'v7k23'
        l_ = 'v7k23' if w == 'v7k26' else 'v7k26'
        reps = [x for x in rep if x['name'] == it['name']]
        stable[it['name']] = dict(family=it['family'], n=it['n'], first=w, stable=all(ok(x, w) and not ok(x, l_) for x in reps))
    ans = lambda r, a: {'model': True, 'cert': False}.get(str(r[a].get('replay', '')).split(':')[0])
    fams = defaultdict(Counter)
    for r in rows:
        fams[r['family']]['sources'] += 1
        for a in ARMS:
            fams[r['family']][a] += ok(r, a)
    s = dict(load=[load0, os.getloadavg()], sources=len(rows), decided={a: sum(ok(r, a) for r in rows) for a in ARMS},
             by_family={f: dict(c) for f, c in sorted(fams.items())},
             stable_gains=sorted(f"{v['family']}:{v['n']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k26'),
             stable_losses=sorted(f"{v['family']}:{v['n']}:{k}" for k, v in stable.items() if v['stable'] and v['first'] == 'v7k23'),
             unstable=sorted(f"{v['family']}:{v['n']}:{k}" for k, v in stable.items() if not v['stable']),
             routes={a: dict(Counter(r[a]['route'] for r in rows if ok(r, a))) for a in ARMS},
             wrong=sum(ok(r, a) and ans(r, a) != r['truth'] for r in rows + rep for a in ARMS))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows + rep))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
