"""AJ11: AG1's 15-source hard remainder (ledger rows with role 'complement' that no offline, isolated or portfolio column
decided) re-run through AG1's one-clock portfolio arms at load < 4. PROTOCOL FROZEN HERE BEFORE THE RUN.
Arms (D17-02's ARMS, AG1's portfolio): v7k23 claude_x257_cdcl_first, v7k23t claude_x251_php_table, v7k25 claude_af12_v7k25;
one AE6.call each (10 s clock), arms rotated per source, calls strictly serial. Before each call the 1-minute load is read;
if it is >= 4 the call waits (up to 300 s, polling every 5 s) and the load at start is recorded either way, with a flag
when still >= 4. Sources: SCRATCH/w6/src/<id>.cnf, sha256 checked against the ledger. Certified results are re-checked
by verifier v11 / verify_model with D21-03's per-child replay; answer compared with the ledger truth (0 wrong required).
Reported per source and arm: result, route, worker CPU, load, replay; compared with AG1's portfolio record (all timeouts).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj11_quiet_remainder SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ11.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/aj11-quiet-remainder')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k23t': 'experiments.claude_x251_php_table', 'v7k25': 'experiments.claude_af12_v7k25'}


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_d21_03_child_cpu as D03
    S, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    L = [json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')]
    rem = [r for r in L if r['role'] == 'complement' and not r['offline_decided'] and not r['isolated_routes'] and not r['portfolio_arms']]
    assert len(rem) == 15
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    arms = list(ARMS)
    for i, r in enumerate(rem):
        src = S / 'w6' / 'src' / f"{r['id']}.cnf"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == r['sha256'], r['id']
        row = dict(id=r['id'], name=r['name'], truth=r['truth'], ag1={a: r['portfolio'][a]['result'] for a in ARMS})
        for a in arms[i % 3:] + arms[:i % 3]:
            t0 = time.time()
            while os.getloadavg()[0] >= 4 and time.time() - t0 < 300:
                time.sleep(5)
            l0 = round(os.getloadavg()[0], 2)
            tag = f"{r['id']}__{a}"
            x = AE6.call(ARMS[a], src, work, tag)
            x.pop('pre_cpu', None)
            x.update(load=l0, load_ge_4=l0 >= 4, waited=round(time.time() - t0, 1))
            if x['result'] == 'certified':
                x['replay'], x['checker_cpu'], _ = D03.replay_isolated(work, tag)
                x['correct'] = x.get('answer') is r['truth'] and x['replay'].endswith('ok')
            row[a] = x
        rows.append(row)
        print(json.dumps(row), flush=True)
    dec = lambda x: x['result'] == 'certified' and x.get('correct')
    summ = dict(sources=len(rows), decided_by_any=sorted(r['id'] for r in rows if any(dec(r[a]) for a in ARMS)),
                decided_per_arm={a: sum(dec(r[a]) for r in rows) for a in ARMS},
                wrong=[(r['id'], a) for r in rows for a in ARMS if r[a]['result'] == 'certified' and not r[a].get('correct')],
                calls_started_at_load_ge_4=sum(r[a]['load_ge_4'] for r in rows for a in ARMS),
                load_range=[min(r[a]['load'] for r in rows for a in ARMS), max(r[a]['load'] for r in rows for a in ARMS)])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
