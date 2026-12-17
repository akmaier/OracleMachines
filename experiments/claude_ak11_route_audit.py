"""AK11: complement audit of AK6's Mycielski route as a union member -- it fires only on Mycielski sources.

Arms on the same blinded sources (paired):
  union        v7k23 (experiments.claude_x257_cdcl_first) with one 10 s CPU clock (AE6.call), v11 replay
  union+route  AK6's route first (frozen at 18cab8d76; v13-checked UNSAT or decline) inside the same 10 s clock; on
               decline, the union's own run (its CPU added to the route's decline time)
Sources: AH4's eight blinded sources (sha256 = manifest) and 20 random-graph colourings: 10 graphs G(n, p) with
n = 10 .. 19 and p = 0.45 (seed 'ak11:graph:i'), chromatic number chi by exact backtracking, each at k = chi - 1
(UNSAT) and k = chi (SAT), AH4's colouring encoding, blinded as AC17 (seed 'ak11:blind:' + canonical hash).
Reported: route firings by source class, changed decisions between the arms, wrong answers, CPU.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ak11_route_audit WORK
Written by Opus (Claude Opus 5.5) for todo.md task AK11.
"""
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/ak11-route-audit')


def chromatic(n, E):
    adj = [set() for _ in range(n)]
    for a, b in E:
        adj[a].add(b)
        adj[b].add(a)
    order = sorted(range(n), key=lambda v: -len(adj[v]))

    def colourable(k):
        col = {}

        def rec(i):
            if i == n:
                return True
            v = order[i]
            used = {col[u] for u in adj[v] if u in col}
            for c in range(min(k, max(col.values(), default=-1) + 2)):
                if c not in used:
                    col[v] = c
                    if rec(i + 1):
                        return True
                    del col[v]
            return False
        return rec(0)
    k = 1
    while not colourable(k):
        k += 1
    return k


def sources():
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ah4_mycielski as AH4
    out = []
    man = json.loads(Path('experiments/results/ah4-mycielski/manifest.json').read_text())
    for m, cnf in AH4.instances():
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ah4:blind:{ch}'))
        e = next(x for x in man if x['canonical_sha256'] == ch)
        assert hashlib.sha256(raw).hexdigest() == e['sha256']
        out.append(dict(kind='mycielski', name=m['graph'], colours=m['colours'], truth=m['truth'], raw=raw))
    for i in range(10):
        n = 10 + i
        rng = random.Random(f'ak11:graph:{i}')
        E = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.45]
        chi = chromatic(n, E)
        for k, truth in ((chi - 1, False), (chi, True)):
            cnf = AH4.colouring(n, E, k)
            ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
            out.append(dict(kind='random', name=f'G{i}_n{n}_chi{chi}', colours=k, truth=truth,
                            raw=AC17.dimacs(AC17.blind(cnf, f'ak11:blind:{ch}'))))
    return out


def main(work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_ak6_mycielski_route as AK6
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work)
    (d / 'src').mkdir(parents=True, exist_ok=True)
    (d / 'certs').mkdir(parents=True, exist_ok=True)
    load0 = os.getloadavg()
    rows = []
    for s in sources():
        name = hashlib.sha256(s['raw']).hexdigest()[:16]
        p = d / 'src' / f'{name}.cnf'
        p.write_bytes(s['raw'])
        u = AE6.call('experiments.claude_x257_cdcl_first', p, d / 'certs', name)
        u.pop('pre_cpu', None)
        if u['result'] == 'certified':
            u['replay'] = R.replay(d / 'certs', name, verifier='verifier/verify_certificate_v11.py')
        uok = u['result'] == 'certified' and str(u.get('replay', '')).endswith('ok')
        union = dict(decided=uok, answer=u['answer'] if uok else None, route=u['route'], cpu=u['cpu'])
        cnf = [tuple(c) for c in VM.read_dimacs(s['raw'])]
        r = AK6.timed(cnf)
        fired = r['result'] == 'UNSAT'
        if fired:
            comb = dict(decided=True, answer=False, route='mycielski', cpu=r['cpu'])
        else:
            comb = dict(decided=union['decided'], answer=union['answer'], route=union['route'],
                        cpu=round(r['cpu'] + (union['cpu'] or 0), 3) if union['cpu'] is not None else None)
            if comb['cpu'] is not None and comb['cpu'] > 10.0 and union['decided']:
                comb['decided'], comb['answer'] = False, None        # the route's decline time pushed it past the clock
        row = dict(kind=s['kind'], name=s['name'], colours=s['colours'], truth=s['truth'], file=name,
                   route_result=r['result'], route_info=r['info'] if not isinstance(r['info'], dict) else 'certificate',
                   route_cpu=r['cpu'], union=union, union_route=comb,
                   changed=(union['decided'], union['answer']) != (comb['decided'], comb['answer']))
        rows.append(row)
        print(json.dumps(row), flush=True)
    wrong = lambda a: sum(r[a]['decided'] and r[a]['answer'] != r['truth'] for r in rows)
    s = dict(load=[load0, os.getloadavg()], sources=len(rows),
             route_fired={k: sum(r['route_result'] == 'UNSAT' for r in rows if r['kind'] == k) for k in ('mycielski', 'random')},
             decided={a: sum(r[a]['decided'] for r in rows) for a in ('union', 'union_route')},
             wrong={a: wrong(a) for a in ('union', 'union_route')},
             changed=[(r['name'], r['colours']) for r in rows if r['changed']],
             route_decline_cpu_max=max(r['route_cpu'] for r in rows if r['route_result'] != 'UNSAT'))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
