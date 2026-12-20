"""Z20-19: audit of December 19-20 rows that state sources are undecided by every route, after the C7 correction (V20-11 /
V20-12 had claimed 'no route' without running the union). FROZEN HERE BEFORE THE RUN.
Step 1 (read, recorded in the doc): grep of research/opus-results/2026-12-19-*.md and 2026-12-20-*.md for 'no route',
'undecided by', 'not decided by any', 'no existing route', 'union cannot / lacks', 'beyond every route'; for each hit,
whether the claim rested on a union run.
Step 2 (run): the named sources of the claims that remain open -- D17-P15's 26 ag1-complement sources undecided by every
arm (ag1-complement-ledger minus D17-03's 15 union decisions) and U19-13's 12 C6 union misses (T19-17) -- each with
today's union variants v7k47 (Z20-02: w8 first, proportional slice, then CDCL) and v7k46 (Z20-01: v7k42 gates + CDCL
first), one AE6.call each (10 s clock), v13_hints replay; v7k23 as reference. Decided / route / CPU per source; 0 wrong
against the recorded truth (z3-only labels marked unchecked).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_z20_19_audit W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task Z20-19.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/z20-19-audit')
ARMS = {'v7k47': 'experiments.claude_z20_02_v7k47', 'v7k46': 'experiments.claude_z20_01_v7k46', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def main(w6, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    led = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    decided = set(json.loads(Path('experiments/results/d17-03-ag1-union/summary.json').read_text())['union']['ids'])
    srcs = {}
    for r in led:
        if r['id'] not in decided:
            srcs[r['id']] = dict(name=r['name'], truth=r['truth'], origin='D17-P15', label=r.get('offline', {}).get('result'))
    for r in json.loads(Path('experiments/results/u19-13-c6-misses/run.json').read_text())['rows']:
        e = srcs.setdefault(r['id'], dict(name=r['name'], truth=r['truth'], origin='U19-13'))
        if e['origin'] != 'U19-13':
            e['origin'] += '+U19-13'
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    rows = []
    for sid, s in sorted(srcs.items()):
        p = Path(w6) / 'src' / f'{sid}.cnf'
        row = dict(id=sid, **s, load=round(os.getloadavg()[0], 1))
        for a, mod in ARMS.items():
            r = AE6.call(mod, p, certs, f'{sid}__{a}')
            r.pop('pre_cpu', None)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f'{sid}__{a}', verifier='verifier/verify_certificate_v13_hints.py')
            row[a] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    truth = lambda t: {'False': False, 'True': True}.get(t, t) if isinstance(t, str) else t
    summ = dict(sources=len(rows), decided={a: sum(ok(r[a]) for r in rows) for a in ARMS},
                newly_decided=[r['id'] for r in rows if any(ok(r[a]) for a in ARMS)],
                wrong=[(r['id'], a) for r in rows for a in ARMS if ok(r[a]) and truth(r['truth']) is not None and r[a].get('answer') != truth(r['truth'])])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
