"""AB9: which AA11 gate implications hold by construction and which are accidents of W6?

AA11's five predicates (AA11.predicates, unchanged): sat_shape (Y2.sat_shape_v4), pigeon (W84.pigeon_family nonempty and
X56.p0), xor (pigeon and Y2.xor_triples), split (pigeon and Y2.artificial_split on X60's holes), random (X125.random_cnf).
On W6 (AA11's run.jsonl, 3,500 sources) the following hold without exception:
  implications  xor => pigeon, split => pigeon, random => pigeon
  exclusions    sat_shape x split, random x sat_shape, random x xor, random x split
Classification:
  by construction (from the predicate code; checked here on 2,000 fuzzed CNFs as executable implications)
    xor => pigeon and split => pigeon: AA11 evaluates xor / split only when pigeon holds
    random x xor: X125.random_cnf ends with 'not xor_triples', and xor requires xor_triples
  accidental (a counterexample is constructed and every predicate value is recomputed on it)
    random => pigeon        by construction for widths 3-5 (any clause with distinct variables starts W84's family and X56.p0
                            passes every longest length L <= 5); accidental for widths 6-7: a uniform 6-CNF at the gate's
                            ratio with (m - 1) % 6 != 0 makes p0 decline
    sat_shape x random      a tiny uniform 3-CNF (m divisible by 3, m / 3 <= 8, ratio inside the gate's band)
    sat_shape x split       by construction when the shared longest length L > 5 (sat_shape needs c = 0 mod L, p0 needs
                            c = 1 mod L); accidental for L <= 5: a mixed-encoding pigeonhole formula with exactly k n
                            pigeons over n <= 5 holes
    random x split          searched among uniform-width pigeonhole constructions (all clauses of one width): reported
                            as found or, if none is found, as unrefuted with the reason
  invalid generalization of a by-construction rule: 'xor_triples => pigeon' for the raw predicate (Tseitin parity
  plus eight width-6 clauses on fresh variables, so p0 declines)
Decisions are kept separate from coverage: every counterexample is decided by the frozen v7j worker (10 s) and its
artifact checked by the standalone verifiers (v4 / verify_model), against truth from brute force or V89 CDCL.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ab9_gate_implications WORK
Written by Opus (Claude Opus 5.5) for todo.md task AB9.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/ab9-gate-implications')
NAMES = ('sat_shape', 'pigeon', 'xor', 'split', 'random')


def preds(cnf):
    import experiments.claude_aa11_partition as AA11
    import experiments.claude_y2_policy_v7b as Y2
    p, _ = AA11.predicates([tuple(c) for c in cnf])
    p = {k: bool(p[k]) for k in NAMES}
    p['xor_triples_raw'] = bool(Y2.xor_triples([tuple(c) for c in cnf]))
    return p


def w6_matrix():
    rows = [json.loads(l) for l in open('experiments/results/aa11-partition/run.jsonl')]
    imp, exc = [], []
    for a in NAMES:
        for b in NAMES:
            if a == b:
                continue
            na = sum(r[a] for r in rows)
            if na and not any(r[a] and not r[b] for r in rows):
                imp.append((a, b, na))
            if a < b and na and not any(r[a] and r[b] for r in rows):
                exc.append((a, b, na, sum(r[b] for r in rows)))
    return dict(n=len(rows), counts={k: sum(r[k] for r in rows) for k in NAMES}, implications=imp, exclusions=exc)


def fuzz(n=2000):
    """Executable check of the by-construction rules on random CNFs of mixed shapes."""
    rng = random.Random('ab9:fuzz')
    bad = Counter()
    seen = Counter()
    for i in range(n):
        nv = rng.randrange(4, 40)
        kind = i % 4
        cnf = []
        for _ in range(rng.randrange(4, 160)):
            w = 3 if kind == 0 else rng.choice((1, 2, 2, 3, 3, 4, 6))
            vs = rng.sample(range(1, nv + 1), min(w, nv))
            cnf.append(tuple(v if rng.random() < 0.5 else -v for v in vs))
        if kind == 2:                                       # add XOR gadgets
            for _ in range(rng.randrange(1, 4)):
                a, b, c = rng.sample(range(1, nv + 1), 3)
                cnf += [(-a, -b, -c), (-a, b, c), (a, -b, c), (a, b, -c)]
        if kind == 3:                                       # small pigeonhole cores
            import experiments.claude_x58_shape_refusal as X58
            cnf = [tuple(c) for c in X58.php(rng.choice((1, 2)), rng.randrange(3, 7), [rng.choice(('sinz', 'order', 'totalizer', 'bubble', 'commander')) for _ in range(8)])]
        p = preds(cnf)
        for k, v in p.items():
            seen[k] += v
        bad['xor=>pigeon'] += p['xor'] and not p['pigeon']
        bad['split=>pigeon'] += p['split'] and not p['pigeon']
        bad['random&xor'] += p['random'] and p['xor']
    return dict(n=n, violations=dict(bad), predicate_counts=dict(seen))


def ce_random_without_pigeon(rng):
    # for widths 3-5 random => pigeon holds by construction (p0's 'ambiguous' branch); width 6: p0 needs (m - 1) % 6 == 0
    for t in range(400):
        n = rng.randrange(14, 30)
        m = round(43.37 * n)
        if (m - 1) % 6 == 0:
            m += 1
        cnf = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 6)) for _ in range(m)]
        p = preds(cnf)
        if p['random'] and not p['pigeon']:
            return cnf, p, t
    return None, None, 400


def ce_shape_and_random(rng):
    for t in range(4000):
        n = rng.choice((5, 6))
        m = rng.choice((18, 21, 24))
        cnf = [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(m)]
        if len({abs(l) for c in cnf for l in c}) != n:
            continue
        p = preds(cnf)
        if p['random'] and p['sat_shape']:
            return cnf, p, t
    return None, None, 4000


def ce_shape_and_split(rng):
    import experiments.claude_x58_shape_refusal as X58
    encs = ('sinz', 'totalizer', 'commander', 'order', 'bubble', 'adder')
    for t in range(200):
        k, n = rng.choice(((2, 4), (2, 5), (3, 4), (3, 5), (2, 3)))      # p0 passes unconditionally only for L <= 5
        pat = [rng.choice(encs) for _ in range(n)]
        cnf = [tuple(c) for c in X58.php(k, n, pat)]
        cnf = cnf[1:]                                       # drop pigeon 0's at-least-one clause: k n pigeons remain
        p = preds(cnf)
        if p['sat_shape'] and p['split']:
            return cnf, p, t
    return None, None, 200


def ce_random_and_split(rng):
    """Uniform-width pigeonhole constructions: p pigeons over h holes (width-h at-least-one clauses), hole capacity
    c = h - 1 encoded naively by width-h clauses; mixed by giving holes different capacities through padding."""
    for t in range(300):
        h = 3
        p = rng.randrange(5, 9)
        x = lambda i, j: i * h + j + 1
        cnf = [tuple(x(i, j) for j in range(h)) for i in range(p)]
        from itertools import combinations
        for j in range(h):
            cap = rng.choice((1, 2))
            for S in combinations(range(p), cap + 1):
                cl = tuple(-x(i, j) for i in S)
                cnf.append(cl + tuple(-x(S[0], j) for _ in range(h - len(cl))) if len(cl) < h else cl)
        cnf = [tuple(dict.fromkeys(c)) for c in cnf]
        pr = preds(cnf)
        if pr['random'] and pr['split']:
            return cnf, pr, t
    return None, None, 300


def ce_xor_raw():
    """Tseitin parity (xor_triples) plus eight width-6 clauses on fresh variables: the longest length L = 6 > 5 with
    (8 - 1) % 6 != 0, so X56.p0 declines and pigeon is false while xor_triples holds."""
    import experiments.claude_aa9_row_transcript as AA9
    cnf, truth = AA9.instance(20, 'ab9:parity', 'verbatim')
    cnf = [tuple(c) for c in cnf]
    n = max(abs(l) for c in cnf for l in c)
    rng = random.Random('ab9:xor6')
    extra = [tuple(n + 1 + v if rng.random() < 0.5 else -(n + 1 + v) for v in rng.sample(range(12), 6)) for _ in range(8)]
    return cnf + extra, preds(cnf + extra), truth


def truth_of(cnf):
    from collections import Counter as C
    import experiments.claude_v89_fast_cdcl as V89
    vs = sorted({abs(l) for c in cnf for l in c})
    if len(vs) <= 18:
        for bits in product((False, True), repeat=len(vs)):
            A = dict(zip(vs, bits))
            if all(any(A[abs(l)] == (l > 0) for l in c) for c in cnf):
                return True
        return False
    return V89.cdcl([tuple(c) for c in cnf], C())[0] == 'SAT'


def decide(cnf, d, name):
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x125_policy_v7i as V7J
    p = Path(d) / f'{name}.cnf'
    p.write_text(W6.dimacs([list(c) for c in cnf]))
    r = V7J.call_full('experiments.claude_x125_policy_v7i', p, 'None', Path(d), f'{name}__v7j')
    c, m = Path(d) / f'{name}__v7j.cert.json', Path(d) / f'{name}__v7j.model.json'
    chk = None
    if c.exists():
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_certificate_v4 as V4; ok, w = V4.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(c)])
        chk = ('UNSAT', pr.returncode == 0)
    elif m.exists():
        pr = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_model as VM; ok, w = VM.verify(sys.argv[1]); sys.exit(0 if ok else 1)', str(m)])
        chk = ('SAT', pr.returncode == 0)
    return dict(result=r['result'], route=r['route'], cpu=r['cpu'], artifact=chk)


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rng = random.Random('ab9')
    res = dict(w6=w6_matrix(), fuzz=fuzz(), counterexamples={})
    print(json.dumps(res['w6']), flush=True)
    print(json.dumps(res['fuzz']), flush=True)
    for name, fn in (('random_without_pigeon', lambda: ce_random_without_pigeon(rng)), ('sat_shape_and_random', lambda: ce_shape_and_random(rng)),
                     ('sat_shape_and_split', lambda: ce_shape_and_split(rng)), ('random_and_split', lambda: ce_random_and_split(rng))):
        cnf, p, tries = fn()
        e = dict(found=cnf is not None, tries=tries)
        if cnf:
            truth = truth_of(cnf)
            e.update(predicates=p, clauses=len(cnf), variables=max(abs(l) for c in cnf for l in c), truth_sat=truth, v7j=decide(cnf, work, name))
            e['answer_ok'] = e['v7j']['artifact'] is None or (e['v7j']['artifact'][1] and (e['v7j']['artifact'][0] == 'SAT') == truth)
            (OUT / f'{name}.cnf').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf))
        res['counterexamples'][name] = e
        print(name, json.dumps(e), flush=True)
    cnf, p, truth = ce_xor_raw()
    e = dict(found=p['xor_triples_raw'] and not p['pigeon'], predicates=p, clauses=len(cnf), truth_sat=truth, v7j=decide(cnf, work, 'xor_triples_without_pigeon'))
    e['answer_ok'] = e['v7j']['artifact'] is None or (e['v7j']['artifact'][1] and (e['v7j']['artifact'][0] == 'SAT') == truth)
    res['counterexamples']['xor_triples_without_pigeon'] = e
    print('xor_raw', json.dumps(e), flush=True)
    (OUT / 'run.json').write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
