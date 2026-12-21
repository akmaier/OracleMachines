"""AJ5: complement audit -- with PYTHONHASHSEED fixed for both arms, does v7k23r2 vs v7k23 give the same per-source decisions
in three repeated runs on X253, and does the transcript route's flakiness (AI5: mod5_onehot__98_3 decided in some runs,
not others, under both arms) disappear? PROTOCOL FROZEN HERE BEFORE THE RUN.
Panel: X253's 208 sources (x253-heldout13/j3/run.jsonl; bytes SCRATCH/x253/src/<id>.cnf, sha256 checked). Arms: v7k23r2
(claude_ai5_v7k23r2) and v7k23 (claude_x257_cdcl_first), one AE6.call each (10 s clock), arm order alternating by source
and round. Every worker inherits PYTHONHASHSEED=0 (set in the parent's environment before the first call). Three
rounds, calls strictly serial; 1-minute load recorded per call. Certified results replayed by v11 (x207 replay).
Reported: per arm, sources whose decision differs between rounds (decided = certified + replay ok + answer = truth);
per round, sources decided by exactly one arm; the 10 mod5_onehot sources' results and routes in all rounds; 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj5_hashseed_audit SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ5.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/aj5-hashseed-audit')
ARMS = {'v7k23r2': 'experiments.claude_ai5_v7k23r2', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def main(scratch, work):
    os.environ['PYTHONHASHSEED'] = '0'
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    S, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = [json.loads(l) for l in open('experiments/results/x253-heldout13/j3/run.jsonl')]
    for s in srcs:
        assert hashlib.sha256((S / 'x253' / 'src' / f"{s['id']}.cnf").read_bytes()).hexdigest() == s['sha256'], s['id']
    log = OUT / 'run.jsonl'
    done = {(json.loads(l)['round'], json.loads(l)['id']) for l in log.open()} if log.exists() else set()
    with log.open('a') as f:
        for rnd in range(3):
            for i, s in enumerate(srcs):
                if (rnd, s['id']) in done:
                    continue
                row = dict(round=rnd, id=s['id'], family=s['family'], truth=s['truth'])
                for a in (list(ARMS) if (i + rnd) % 2 == 0 else list(ARMS)[::-1]):
                    nm = f"{s['id']}_{rnd}__{a}"
                    l0 = round(os.getloadavg()[0], 2)
                    r = AE6.call(ARMS[a], S / 'x253' / 'src' / f"{s['id']}.cnf", certs, nm)
                    r.pop('pre_cpu', None)
                    r['load'] = l0
                    if r['result'] == 'certified':
                        r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
                    for q in certs.glob(f'{nm}.*'):
                        q.unlink()
                    row[a] = r
                f.write(json.dumps(row) + '\n')
                f.flush()
    rows = [json.loads(l) for l in log.open()]
    dec = lambda r, t: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r.get('answer') is t
    by = {}
    for r in rows:
        by.setdefault(r['id'], {})[r['round']] = r
    unstable = {a: sorted(i for i, rs in by.items() if len({dec(rs[k][a], rs[k]['truth']) for k in rs}) > 1) for a in ARMS}
    per_round = {k: dict(decided={a: sum(dec(r[a], r['truth']) for r in rows if r['round'] == k) for a in ARMS},
                         only=dict((a, sorted(r['id'] for r in rows if r['round'] == k and dec(r[a], r['truth']) and not dec(r[b], r['truth'])))
                                   for a, b in (('v7k23r2', 'v7k23'), ('v7k23', 'v7k23r2'))))
                 for k in range(3)}
    mod5 = {i: {k: {a: (rs[k][a]['result'], rs[k][a].get('route'), rs[k][a]['cpu']) for a in ARMS} for k in sorted(rs)}
            for i, rs in by.items() if rs[0]['family'] == 'mod5_onehot'}
    summ = dict(sources=len(by), rounds=3, pythonhashseed='0', unstable_per_arm=unstable, per_round=per_round,
                wrong=[(r['id'], r['round'], a) for r in rows for a in ARMS if r[a]['result'] == 'certified' and r[a].get('answer') is not r['truth']],
                load_range=[min(r[a]['load'] for r in rows for a in ARMS), max(r[a]['load'] for r in rows for a in ARMS)], mod5_onehot=mod5)
    (OUT / 'run.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != 'mod5_onehot'}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
