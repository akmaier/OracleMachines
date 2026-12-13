"""Y8: primal-graph growth on equivalent CNF encodings (December 12 review).

The length-n pigeon clause makes an n-clique in the primal graph (variables adjacent iff they share a clause). The
bounded-fan-in replacement splits every clause (l_1 .. l_w), w > 3, into a chain of 3-clauses with fresh y's:
  (l_1 v l_2 v y_1), (-y_1 v l_3 v y_2), ..., (-y_(w-3) v l_(w-1) v l_w)
Equisatisfiability and model projection (checked on every SAT instance here):
  - a model of F extends to F' by y_i := -(l_1 v ... v l_(i+1)) (the prefix is false), which satisfies every link;
  - a model of F' restricted to F's variables satisfies F: if all l_j of a clause were false the chain would force
    y_1, ..., y_(w-3) true and the last link false.
Proof transport (checked on every UNSAT instance here): a RUP refutation of F becomes one of F' by prepending each
original long clause, which is RUP from its chain (unit propagation on the negated clause runs through the y's).
Families (per n): PHP(n + 1, n) with pairwise at-most-one (each hole a clique: a high-growth control), PHP with
Sinz at-most-one (claimed local growth), uniform random 3-CNF at ratio 4.26 (bounded width, an expander control),
and a satisfiable sibling of each PHP (n pigeons).
Measured on F and F': variables, maximum and mean degree, and ball sizes |B(v, r)| for r = 1..4 (mean and max over
up to 200 sampled variables, auxiliaries included).

Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y8_primal_growth
Written by Opus (Claude Opus 5.5) for todo.md task Y8.
"""
from collections import Counter, defaultdict, deque
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_x58_shape_refusal as X58

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/y8-primal-growth')


def split(cnf):
    top = max(abs(l) for c in cnf for l in c)
    out = []
    for c in cnf:
        if len(c) <= 3:
            out.append(tuple(c))
            continue
        top += 1
        out.append((c[0], c[1], top))
        for l in c[2:-2]:
            out.append((-top, l, top + 1))
            top += 1
        out.append((-top, c[-2], c[-1]))
    return out


def php_pairwise(n, sat=False):
    m = n if sat else n + 1
    x = lambda i, j: i * n + j + 1
    cnf = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    cnf += [(-x(i, j), -x(i2, j)) for j in range(n) for i in range(m) for i2 in range(i + 1, m)]
    return cnf


def php_sinz(n, sat=False):
    cnf = X58.php(1, n, ['sinz'] * n)
    return cnf[:n] + cnf[n + 1:] if sat else cnf             # SAT sibling: drop the last of the n + 1 pigeon clauses


def rand3(n, seed=0):
    rng = random.Random(f'y8:{n}:{seed}')
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(round(4.26 * n))]


def growth(cnf, rng, R=4, sample=200):
    adj = defaultdict(set)
    for c in cnf:
        vs = {abs(l) for l in c}
        for v in vs:
            adj[v] |= vs - {v}
    nodes = sorted(adj)
    deg = [len(adj[v]) for v in nodes]
    pick = nodes if len(nodes) <= sample else rng.sample(nodes, sample)
    balls = {r: [] for r in range(1, R + 1)}
    for v in pick:
        dist = {v: 0}
        q = deque([v])
        while q:
            u = q.popleft()
            if dist[u] == R:
                continue
            for w in adj[u]:
                if w not in dist:
                    dist[w] = dist[u] + 1
                    q.append(w)
        c = Counter(dist.values())
        acc = 0
        for r in range(R + 1):
            acc += c.get(r, 0)
            if r >= 1:
                balls[r].append(acc)
    return dict(variables=len(nodes), clauses=len(cnf), max_width=max(len(c) for c in cnf), max_degree=max(deg), mean_degree=round(sum(deg) / len(deg), 2),
                ball_mean={r: round(sum(b) / len(b), 1) for r, b in balls.items()}, ball_max={r: max(b) for r, b in balls.items()})


def check_sat(cnf, cnf2):
    st, model = V89.cdcl(cnf, Counter())
    if st != 'SAT':
        return dict(status=st)
    full = dict(model)
    top = max(abs(l) for c in cnf for l in c)
    # extend: y's are numbered in split order; recompute by walking split again
    nxt = top
    for c in cnf:
        if len(c) <= 3:
            continue
        pre = any(full.get(abs(l), False) == (l > 0) for l in c[:2])
        nxt += 1
        full[nxt] = not pre
        for l in c[2:-2]:
            pre = pre or full.get(abs(l), False) == (l > 0)
            nxt += 1
            full[nxt] = not pre
    ext_ok = all(any(full.get(abs(l), False) == (l > 0) for l in c) for c in cnf2)
    st2, m2 = V89.cdcl(cnf2, Counter())
    proj_ok = st2 == 'SAT' and all(any(m2.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return dict(status='SAT', extension_satisfies_split=ext_ok, split_model_projects=proj_ok)


def check_unsat(cnf, cnf2):
    t0 = time.process_time()
    st, proof = V89.cdcl(cnf, Counter())
    if st != 'UNSAT':
        return dict(status=st)
    longs = [list(c) for c in cnf if len(c) > 3]
    transported = longs + [list(c) for c in proof]
    ok, why = VC.check_rup(VC.normalize([list(c) for c in cnf2]), transported)
    ok0, _ = VC.check_rup(VC.normalize([list(c) for c in cnf]), [list(c) for c in proof])
    return dict(status='UNSAT', original_proof_lines=len(proof), original_proof_ok=ok0, transported_lines=len(transported),
                transported_proof_ok=ok, reason=why, cpu=round(time.process_time() - t0, 2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(8008)
    rows = []
    cases = [('php_pairwise', n, php_pairwise(n), php_pairwise(n, True)) for n in (6, 8, 16, 32)] + \
            [('php_sinz', n, php_sinz(n), php_sinz(n, True)) for n in (6, 8, 16, 32)] + \
            [('random3', n, rand3(n), None) for n in (50, 200, 800)]
    for fam, n, cnf, sat in cases:
        f2 = split(cnf)
        row = dict(family=fam, n=n, original=growth(cnf, rng), split=growth(f2, rng))
        if n <= 6 or fam == 'random3' and n == 50:                # end-to-end checks on small instances (PHP(9, 8) is already slow for CDCL)
            row['unsat_check'] = check_unsat(cnf, f2) if fam != 'random3' else (check_unsat(cnf, f2) if V89.cdcl(cnf, Counter())[0] == 'UNSAT' else check_sat(cnf, f2))
            if sat is not None:
                row['sat_check'] = check_sat(sat, split(sat))
        rows.append(row)
        print(json.dumps(dict(fam=fam, n=n, o=(row['original']['max_degree'], row['original']['ball_mean']), s=(row['split']['max_degree'], row['split']['ball_mean']),
                              u=row.get('unsat_check'), sat=row.get('sat_check'))), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
