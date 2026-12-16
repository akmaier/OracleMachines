"""AC15: a valid source family outside every current fixed-budget scheme, built from AC10's most frequent undecided
cell (the all-false cell: wphp holes of encodings without a stored or explicit family proof).

Family W5C(n): weighted pigeonhole with capacity k = 5 per hole, every hole encoded by the commander encoding
(V72.enc_commander, groups of k + 2 = 7), n holes; UNSAT sibling m = 5n + 1 pigeons, SAT sibling m = 5n pigeons
(V72.wphp(5, n, sat, 'commander')). One SAT and one UNSAT presentation per size.
Structural predicates proved to fail for ALL n >= 2 (both siblings):
  family gate (v7k23: X213.possible with PRE_ENCS = order / sinz; v7k23t: X251's narrowed possible, table k = 3 only;
               X216's tables k = 2..4): a commander hole over m inputs at k = 5 never has the local clause count of an
               order or sinz hole over m inputs. Checked exactly for 7 <= m <= 2,000 and by periodicity beyond: for m >=
               14, count(order, m + 7) - count(order, m) = 161 and count(commander, m + 7) - count(commander, m) = 153
               (both checked for all m in range), so order - commander grows by 8 per period and its minimum over
               one period (m = 7..13) bounds it from below; sinz < commander likewise (sinz grows by 77 per period).
               No stored entry exists for k = 5 (X216: k = 2..4; X251: k = 3). Hence the gate never fires.
  random / threshold gates: they require one clause width (X125.random_cnf) / pure 3-CNF; W5C has pigeon clauses of
               width n and commander clauses of widths 1 .. 7 for every n >= 2.
Measured only (heuristic or size-dependent predicates): AC10's nine gate predicates on n = 4, 8, 16, 32, 64, both
siblings; and the frozen union end to end (v7k23, v7k23t; 10 s each) on n = 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64
-- the smallest n each arm decides is the smallest counterexample to "outside every scheme at every size" (host load
recorded: measured failures under load are reported as such).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ac15_outside_family WORK
Written by Opus (Claude Opus 5.5) for todo.md task AC15.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/ac15-outside-family')
K = 5


def size_proof():
    import experiments.claude_x213_family_pre as X213
    hs = lambda e, m: X213.hole_size(e, K, m)
    eq, per = [], []
    for m in range(K + 2, 2001):
        c, o, s = hs('commander', m), hs('order', m), hs('sinz', m)
        if c in (o, s):
            eq.append(m)
        if m >= 14 and m + 7 <= 2000:
            per.append((hs('order', m + 7) - o, hs('commander', m + 7) - c, hs('sinz', m + 7) - s))
    window = [(m, hs('order', m) - hs('commander', m), hs('commander', m) - hs('sinz', m)) for m in range(7, 21)]
    return dict(coincidences_7_2000=eq, period_steps=sorted(set(per)), window=window,
                min_order_minus_commander=min(w[1] for w in window), min_commander_minus_sinz=min(w[2] for w in window))


def build(n, sat):
    import experiments.claude_v72_heldout_encodings as V72
    cnf = V72.wphp(K, n, sat, 'commander')
    nv = max(abs(l) for c in cnf for l in c)
    return (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()


def main(work):
    import experiments.claude_ac10_miss_cells as AC10
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    (d / 'certs').mkdir(parents=True, exist_ok=True)
    s = dict(size_proof=size_proof())
    print(json.dumps(s['size_proof'])[:600], flush=True)
    files = {}
    for n in (2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64):
        for sat in (False, True):
            raw = build(n, sat)
            p = d / 'src' / f'w5c_{n}_{"sat" if sat else "unsat"}.cnf'
            p.write_bytes(raw)
            files[(n, sat)] = (p, hashlib.sha256(raw).hexdigest(), len(raw))
    gates = []
    for n in (4, 8, 16, 32, 64):
        for sat in (False, True):
            g = AC10.signature(str(files[(n, sat)][0]))
            gates.append(dict(n=n, sat=sat, sig=g['sig'], cpu=g['cpu']))
            print(json.dumps(gates[-1]), flush=True)
    s['gates'] = gates
    import experiments.claude_x207_replay_v8 as R
    runs = []
    load0 = os.getloadavg()
    for (n, sat), (p, h, size) in files.items():
        row = dict(n=n, sat=sat, sha256=h, bytes=size)
        for arm, mod in (('v7k23', 'experiments.claude_x257_cdcl_first'), ('v7k23t', 'experiments.claude_x251_php_table')):
            nm = f'{p.stem}__{arm}'
            for q in (d / 'certs').glob(f'{nm}.*'):
                q.unlink()
            pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', mod, 'one', str(p), 'None', str(d / 'certs'), nm], capture_output=True, text=True)
            ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
            fin = next((e for e in ev if 'final' in e), None)
            r = dict(result=fin['final'] if fin else 'timeout', route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0)
            if r['result'] == 'certified':
                r['replay'] = R.replay(d / 'certs', nm, verifier='verifier/verify_certificate_v11.py')
                r['answer_correct'] = fin.get('answer') == sat
            row[arm] = r
        runs.append(row)
        print(json.dumps(row), flush=True)
    s['runs'] = runs
    s['load'] = [load0, os.getloadavg()]
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s['smallest_decided'] = {arm: {sib: min((r['n'] for r in runs if r['sat'] == (sib == 'sat') and ok(r[arm])), default=None) for sib in ('sat', 'unsat')}
                             for arm in ('v7k23', 'v7k23t')}
    s['largest_decided'] = {arm: {sib: max((r['n'] for r in runs if r['sat'] == (sib == 'sat') and ok(r[arm])), default=None) for sib in ('sat', 'unsat')}
                            for arm in ('v7k23', 'v7k23t')}
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k in ('smallest_decided', 'largest_decided', 'load')}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
