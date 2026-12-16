"""AF4: an untouched family -- Latin-square completion (quasigroup with holes) -- against the frozen union.
GENERATOR, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.

Family (no experiment module poses Latin-square completion as a SAT instance; measure_cnf_palette_abelian.py only
enumerates order-4 Latin squares for a group census):
  square     a Latin square of order n drawn by the Jacobson-Matthews Markov chain (n^3 moves from the cyclic square,
             rng 'af4:square:<n>'), so it is not isotopic to a group table by construction
  holes      40 % of the n^2 cells emptied (rng 'af4:holes:<n>'); preset cells are the rest
  encoding   reduced QWH encoding: variable x(r, c, s) for every empty cell (r, c) and symbol s used by no preset cell of
             row r or column c; per empty cell at-least-one + pairwise at-most-one; per row and per missing symbol
             at-least-one over its empty cells + pairwise at-most-one; the same per column
  SAT        the instance as is (the original square completes it); truth True by construction
  UNSAT      the same instance plus one unit clause x(r, c, s) forcing an empty cell to a symbol s != the original;
             candidates (r, c, s) drawn in order from rng 'af4:unsat:<n>', each checked with z3 (independent of the
             union, 60 s per check); the first candidate z3 proves UNSAT is kept, the number of SAT candidates skipped
             is recorded; if 40 candidates pass without an UNSAT proof the order gets no UNSAT sibling (recorded)
  orders     n = 10 .. 20 (11 orders, up to 22 sources)
Blinding (as AC17): signed variable permutation + literal and clause shuffle (seed 'af4:blind:' + canonical hash),
named by sha256[:16]; the manifest is read only by the evaluator after all runs.
Arm and clock: the frozen union v7k23 (experiments.claude_x257_cdcl_first), one 10 s CPU clock per source, every
certificate replayed by verifier v11. Reported: per order and truth the result, route, CPU, replay; the first miss
(smallest order not decided) per truth; host load recorded.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_af4_latin_completion generate WORK
  python3 -m experiments.claude_af4_latin_completion evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task AF4.
"""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/af4-latin-completion')
ORDERS = tuple(range(10, 21))
HOLES = 0.40


def jacobson_matthews(n, rng):
    M = [[[1 if (r + c) % n == s else 0 for s in range(n)] for c in range(n)] for r in range(n)]
    improper = None
    for _ in range(n ** 3):
        if improper is None:
            while True:
                r, c, s = rng.randrange(n), rng.randrange(n), rng.randrange(n)
                if M[r][c][s] == 0:
                    break
            r2 = next(i for i in range(n) if M[i][c][s] == 1)
            c2 = next(j for j in range(n) if M[r][j][s] == 1)
            s2 = next(k for k in range(n) if M[r][c][k] == 1)
        else:
            r, c, s = improper
            r2 = rng.choice([i for i in range(n) if M[i][c][s] == 1])
            c2 = rng.choice([j for j in range(n) if M[r][j][s] == 1])
            s2 = rng.choice([k for k in range(n) if M[r][c][k] == 1])
        for (a, b, d), dv in (((r, c, s), 1), ((r, c2, s2), 1), ((r2, c, s2), 1), ((r2, c2, s), 1),
                              ((r, c, s2), -1), ((r, c2, s), -1), ((r2, c, s), -1), ((r2, c2, s2), -1)):
            M[a][b][d] += dv
        improper = (r2, c2, s2) if M[r2][c2][s2] == -1 else None
    while improper is not None:                               # finish in a proper state
        r, c, s = improper
        r2 = rng.choice([i for i in range(n) if M[i][c][s] == 1])
        c2 = rng.choice([j for j in range(n) if M[r][j][s] == 1])
        s2 = rng.choice([k for k in range(n) if M[r][c][k] == 1])
        for (a, b, d), dv in (((r, c, s), 1), ((r, c2, s2), 1), ((r2, c, s2), 1), ((r2, c2, s), 1),
                              ((r, c, s2), -1), ((r, c2, s), -1), ((r2, c, s), -1), ((r2, c2, s2), -1)):
            M[a][b][d] += dv
        improper = (r2, c2, s2) if M[r2][c2][s2] == -1 else None
    L = [[next(s for s in range(n) if M[r][c][s] == 1) for c in range(n)] for r in range(n)]
    assert all(sorted(row) == list(range(n)) for row in L) and all(sorted(L[r][c] for r in range(n)) == list(range(n)) for c in range(n))
    return L


def qwh(L, holes):
    n = len(L)
    pre = {(r, c): L[r][c] for r in range(n) for c in range(n) if (r, c) not in holes}
    rowuse = [{pre[(r, c)] for c in range(n) if (r, c) in pre} for r in range(n)]
    coluse = [{pre[(r, c)] for r in range(n) if (r, c) in pre} for c in range(n)]
    var = {}
    for (r, c) in sorted(holes):
        for s in range(n):
            if s not in rowuse[r] and s not in coluse[c]:
                var[(r, c, s)] = len(var) + 1
    cnf = []

    def exactly_one(vs):
        cnf.append(tuple(vs))
        cnf.extend((-a, -b) for a, b in combinations(vs, 2))
    for (r, c) in sorted(holes):
        exactly_one([var[(r, c, s)] for s in range(n) if (r, c, s) in var])
    for r in range(n):
        for s in set(range(n)) - rowuse[r]:
            exactly_one([var[(r, c, s)] for c in range(n) if (r, c, s) in var])
    for c in range(n):
        for s in set(range(n)) - coluse[c]:
            exactly_one([var[(r, c, s)] for r in range(n) if (r, c, s) in var])
    return cnf, var


def z3_sat(cnf, timeout_s=60):
    import z3
    sol = z3.Solver()
    sol.set('timeout', timeout_s * 1000)
    X = {}
    lit = lambda l: (X.setdefault(abs(l), z3.Bool(f'x{abs(l)}')) if l > 0 else z3.Not(X.setdefault(abs(l), z3.Bool(f'x{abs(l)}'))))
    for c in cnf:
        sol.add(z3.Or([lit(l) for l in c]))
    res = sol.check()
    return True if res == z3.sat else False if res == z3.unsat else None


def instances():
    for n in ORDERS:
        L = jacobson_matthews(n, random.Random(f'af4:square:{n}'))
        cells = [(r, c) for r in range(n) for c in range(n)]
        holes = set(random.Random(f'af4:holes:{n}').sample(cells, round(HOLES * n * n)))
        cnf, var = qwh(L, holes)
        yield dict(family='qwh', order=n, truth=True, cnf=cnf, extra=None)
        rng = random.Random(f'af4:unsat:{n}')
        cands = [(r, c, s) for (r, c, s) in var if s != L[r][c]]
        rng.shuffle(cands)
        skipped = 0
        for (r, c, s) in cands[:40]:
            t = z3_sat(cnf + [(var[(r, c, s)],)])
            if t is False:
                yield dict(family='qwh_forced', order=n, truth=False, cnf=cnf + [(var[(r, c, s)],)],
                           extra=dict(cell=[r, c], symbol=s, original=L[r][c], sat_candidates_skipped=skipped))
                break
            skipped += 1
        else:
            yield dict(family='qwh_forced', order=n, truth=None, cnf=None, extra=dict(no_unsat_within=40, skipped=skipped))


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    man = []
    for it in instances():
        if it['cnf'] is None:
            man.append(dict(family=it['family'], order=it['order'], truth=None, **it['extra']))
            continue
        canon = AC17.dimacs(it['cnf'])
        ch = hashlib.sha256(canon).hexdigest()
        raw = AC17.dimacs(AC17.blind(it['cnf'], f'af4:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, family=it['family'], order=it['order'], truth=it['truth'],
                        clauses=len(it['cnf']), bytes=len(raw), **(it['extra'] or {})))
        print(json.dumps({k: v for k, v in man[-1].items() if k not in ('sha256', 'canonical_sha256')}), flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import os
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    d = Path(work)
    certs = d / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    names = sorted(p.stem for p in (d / 'src').glob('*.cnf'))
    load0 = os.getloadavg()
    runs = []
    for nm in names:
        r = AE6.call('experiments.claude_x257_cdcl_first', d / 'src' / f'{nm}.cnf', certs, nm)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
        r.pop('pre_cpu', None)
        runs.append(dict(name=nm, **r))
        print(json.dumps(runs[-1]), flush=True)
    load1 = os.getloadavg()
    man = {m['name']: m for m in json.loads((OUT / 'manifest.json').read_text()) if 'name' in m}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    for r in runs:
        m = man[r['name']]
        r.update(family=m['family'], order=m['order'], truth=m['truth'], correct=(r['answer'] == m['truth']) if ok(r) else None)
    runs.sort(key=lambda r: (r['family'], r['order']))
    s = dict(load=[load0, load1])
    for fam in ('qwh', 'qwh_forced'):
        rs = [r for r in runs if r['family'] == fam]
        s[fam] = dict(n=len(rs), decided=sum(ok(r) for r in rs), wrong=sum(ok(r) and not r['correct'] for r in rs),
                      first_miss=min((r['order'] for r in rs if not ok(r)), default=None),
                      per_order={r['order']: (r['result'], r['route'], r['cpu']) for r in rs})
    (OUT / 'eval.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in runs))
    (OUT / 'eval.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
