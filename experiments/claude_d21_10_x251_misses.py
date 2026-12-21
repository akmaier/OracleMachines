"""D21-10: the 41 X251 misses (v7k17 not certified in x251-php-table/w6) reconciled with AG1's 15 and X238's 13 records.
Groups: AG1 = IDs some AG1 portfolio arm (v7k23 / v7k23t / v7k25) certified with replay ok (dec20 audit mask != '---');
X238 = IDs X238's v7k18a certified with answer = truth. shared / AG1-only / X238-only / neither.
Hashes per ID: manifest (y3-identity-join, w6), X251 and X238 bytes_sha256 (witnessed at execution), AG1 ledger sha256,
dec20 audit source_sha256 -- all must agree.
Columns kept apart: STATUS (each record's result / answer), REPLAY (independent checker verdict as recorded; X238 and X251
record none -- X238's 'replay.jsonl' re-runs changed calls, it does not check witnesses), BUDGET (worker CPU under the
10 s RLIMIT clock; checker CPU where recorded -- AG1 and X238 record none).
Evidence inventory for 02403 and 02535 (the X238-only IDs): X238's receipts; whether X238's own witnesses survive (its
work directories SCRATCH/x238w6, SCRATCH/x251w6); files of later runs on these IDs found under SCRATCH (listed, never
used as substitutes).
Run from the repository root: python3 -m experiments.claude_d21_10_x251_misses [SCRATCH]
Written by Opus (Claude Opus 5.5) for todo.md task D21-10.
"""
import json
from pathlib import Path
import sys

R = Path('experiments/results')
OUT = R / 'd21-10-x251-misses'


def jl(p):
    return {r['id']: r for r in (json.loads(l) for l in (R / p).read_text().splitlines() if l.strip())}


def main(scratch=None):
    man = {r['id']: r for r in (json.loads(l) for l in (R / 'y3-identity-join/sources.jsonl').read_text().splitlines()) if r['panel'] == 'w6'}
    x251, x238 = jl('x251-php-table/w6/run.jsonl'), jl('x238-v7k18a/w6/run.jsonl')
    ag1 = jl('ag1-complement-ledger/ledger.jsonl')
    aud = json.loads((R / 'cnf-opus-dec20-review/audit.json').read_text())
    truth = {i: m['truth'] for i, m in man.items()}
    hit = lambda r, i: r['result'] == 'certified' and r.get('answer') is truth[i]
    old = sorted(i for i in x251 if not hit(x251[i]['v7k17'], i))
    assert set(old) == set(aud['source_sha256']) and len(old) == 41
    mask = {i: m for m, ids in aud['mask_ids'].items() for i in ids}
    A = {i for i in old if mask.get(i, '---') != '---'}
    X = {i for i in old if hit(x238[i]['v7k18a'], i)}
    grp = lambda i: 'shared' if i in A and i in X else 'AG1-only' if i in A else 'X238-only' if i in X else 'neither'
    rows = []
    for i in old:
        hs = dict(manifest=man[i]['byte_sha256'], x251=x251[i]['bytes_sha256'], x238=x238[i]['bytes_sha256'],
                  ag1=ag1[i]['sha256'] if i in ag1 else None, dec20=aud['source_sha256'][i])
        vals = {v for v in hs.values() if v is not None}
        pf = ag1[i]['portfolio'] if i in ag1 else {}
        rows.append(dict(
            id=i, name=man[i].get('base'), truth='SAT' if truth[i] else 'UNSAT', group=grp(i),
            hashes_agree=len(vals) == 1, hash=hs['manifest'], ag1_in_ledger=i in ag1, ag1_mask=mask.get(i),
            status=dict(x251_v7k17=x251[i]['v7k17']['result'], x238_v7k18a=f"{x238[i]['v7k18a']['result']}"
                        + (f" ({'correct' if hit(x238[i]['v7k18a'], i) else 'wrong'})" if x238[i]['v7k18a']['result'] == 'certified' else ''),
                        **{f'ag1_{a}': r['result'] for a, r in pf.items()}),
            replay=dict(x251='not recorded', x238='not recorded', **{f'ag1_{a}': r.get('replay') for a, r in pf.items()}),
            budget=dict(x251_v7k17_cpu=x251[i]['v7k17']['cpu'], x238_v7k18a_cpu=x238[i]['v7k18a']['cpu'],
                        **{f'ag1_{a}_cpu': r.get('cpu') for a, r in pf.items()}, checker_cpu='not recorded')))
    cnt = {g: dict(n=sum(r['group'] == g for r in rows), SAT=sum(r['group'] == g and r['truth'] == 'SAT' for r in rows),
                   UNSAT=sum(r['group'] == g and r['truth'] == 'UNSAT' for r in rows), ids=[r['id'] for r in rows if r['group'] == g])
           for g in ('shared', 'AG1-only', 'X238-only', 'neither')}
    ev = {}
    for i in sorted(X - A):
        e = dict(x238_receipt=x238[i]['v7k18a'], x238_v7k17=x238[i]['v7k17'], x251_v7k18a=x251[i]['v7k18a'], x251_v7k17=x251[i]['v7k17'],
                 x238_replay_record='none (replay.jsonl re-runs changed calls only: ' +
                 str(sum(1 for l in (R / 'x238-v7k18a/w6/replay.jsonl').read_text().splitlines() if json.loads(l)['id'] == i)) + ' rows for this ID)',
                 ag1_ledger=i in ag1)
        if scratch:
            S = Path(scratch)
            own = [str(p.relative_to(S)) for d in ('x238w6', 'x251w6', 'x238', 'x251') for p in (S / d).rglob(f'*{i}*')] if S.exists() else []
            later = sorted(str(p.relative_to(S)) for pat in (f'*/{i}__*', f'*/*/{i}__*') for p in S.glob(pat) if not any(str(p.relative_to(S)).startswith(d) for d in ('x238', 'x251')))
            e.update(x238_own_witness=own or 'none survives (X238 / X251 work directories hold no file for this ID)',
                     later_runs_files_not_substitutes=later)
        ev[i] = e
    out = dict(misses=len(old), counts=cnt, all_hashes_agree=all(r['hashes_agree'] for r in rows), evidence_02403_02535=ev, rows=rows)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
