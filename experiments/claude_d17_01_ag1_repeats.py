"""D17-01: how reproducible are AG1's four changed decisions across runs?
Sources: W6 02401 (sat_400_2_1), 02807 (wphp_bubble_sat_4_64), 02870 (wphp_order_4_64), 02903 (wphp_adder_sat_4_64) --
original bytes from the December 17 review archive (experiments/results/cnf-opus-dec17-review/evidence/<sha256>.cnf.gz),
each full sha256 checked against AG1's ledger before any run.
Arms: the two frozen arms whose decisions changed in AG1, v7k23 (experiments.claude_x257_cdcl_first) and v7k25
(experiments.claude_af12_v7k25); per source four pairs in the orders AB, BA, AB, BA (A = v7k23), one AE6.call each
(10 s CPU clock in the worker), certified artifacts replayed by verifier v11 / verify_model in a separate process whose
CPU is measured (independent-checker CPU); host load before and after every call.
Reported per source and arm: verdict, route, worker CPU, replay result and checker CPU in every pair; whether the AG1
change survives every pair (stable), and the original AG1 decision for comparison.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_01_ag1_repeats WORK
Written by Opus (Claude Opus 5.5) for todo.md task D17-01.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import sys

OUT = Path('experiments/results/d17-01-ag1-repeats')
EVID = Path('experiments/results/cnf-opus-dec17-review/evidence')
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7k25': 'experiments.claude_af12_v7k25'}
IDS = ('02401', '02807', '02870', '02903')


def timed_replay(certs, name):
    import experiments.claude_x207_replay_v8 as R
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    out = R.replay(certs, name, verifier='verifier/verify_certificate_v11.py')
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return out, round(r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime, 3)


def main(work):
    import experiments.claude_ae6_v7k25a as AE6
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    certs = work / 'certs'
    certs.mkdir(exist_ok=True)
    ledger = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    rows = []
    for sid in IDS:
        led = ledger[sid]
        cand = [p for p in EVID.glob('*.cnf.gz') if p.name.startswith(led['sha256'][:16])]
        assert len(cand) == 1, (sid, cand)
        raw = gzip.decompress(cand[0].read_bytes())
        full = hashlib.sha256(raw).hexdigest()
        assert full == cand[0].name[:64] and full.startswith(led['sha256'][:16]), sid
        src = work / 'src' / f'{sid}.cnf'
        src.write_bytes(raw)
        for j, order in enumerate((('v7k23', 'v7k25'), ('v7k25', 'v7k23')) * 2):
            for pos, a in enumerate(order):
                nm = f'{sid}_p{j}_{a}'
                load0 = os.getloadavg()[0]
                r = AE6.call(ARMS[a], src, certs, nm)
                load1 = os.getloadavg()[0]
                r.pop('pre_cpu', None)
                if r['result'] == 'certified':
                    r['replay'], r['checker_cpu'] = timed_replay(certs, nm)
                row = dict(id=sid, name=led['name'], sha256=full, pair=j, order=''.join('A' if x == 'v7k23' else 'B' for x in order),
                           position=pos, arm=a, load=[round(load0, 2), round(load1, 2)], ag1=led['portfolio'][a]['result'], **r)
                rows.append(row)
                print(json.dumps(row), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    summ = {}
    for sid in IDS:
        per = {a: [ok(r) for r in rows if r['id'] == sid and r['arm'] == a] for a in ARMS}
        ag1 = {a: ledger[sid]['portfolio'][a]['result'] == 'certified' for a in ARMS}
        summ[sid] = dict(ag1=ag1, decided=per, change_in_ag1=ag1['v7k23'] != ag1['v7k25'],
                         change_survives_every_pair=all(x != y for x, y in zip(per['v7k23'], per['v7k25'])) and
                         all(x == ag1['v7k23'] for x in per['v7k23']) and all(y == ag1['v7k25'] for y in per['v7k25']))
    (OUT / 'runs.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'summary.json').write_text(json.dumps(dict(summary=summ, load_end=os.getloadavg()), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1])
