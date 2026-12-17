"""AJ10 (and AI9): a computer-checked all-r proof of F2ur's propagation step by local windows.

F2ur (AE9): rows j = 0 .. r-1 with variables a_j, x_j, y_j, the row clause set R (one of AC8's 4,050 sets) in every row,
a chain (a_0), (-a_j v a_(j+1)); x chain (x_(r-1)), (x_(r-2)), (-x_(j+1) v x_j). Claim: every signed automorphism
sigma fixes every a_j and x_j (with sign +). AF10 proved the unit step: sigma fixes a_0, x_(r-1), x_(r-2) (r >= 3).
Induction (a chain, then x chain):
  a-step(j): sigma fixes a_0 .. a_j  =>  sigma(a_(j+1)) = a_(j+1)
  x-step(k): sigma fixes every a and x_(k+1) .. x_(r-1)  =>  sigma(x_k) = x_k
Local lemma used for each step. Let c be the step's fixed centre variable (a_j, resp. x_(k+1)). sigma preserves primal
graph distance from c, so it maps the ball B = B(c, w) onto itself layer by layer; it maps every clause with all
variables in B to such a clause; it preserves each literal's full-formula occurrence signature (AC8.sig); and it fixes
the already-fixed literals in B. If no signed bijection pi of B's variables with these four properties moves the
step's target (a_(j+1), resp. x_k), the step holds. The check is exhaustive backtracking over pi.
All r at once: B(c, w) spans rows within w of c's row, and its clauses, distances and signatures depend only on R and on
the distances from c's row to row 0 and to row r-1, capped (lower: w + 1 = 'far'; upper: w + 2 = 'far', since the units
sit on rows r-1 and r-2). Each (R, capped lower, capped upper) type is realised by the smallest r with these caps, so
checking every type checks every (j, r) with r >= 3 (types realised only below r = 3 are covered by AE9's exhaustive
r = 2 check).
Output per R: 'closed' (every a- and x-step type has no moving pi) or the first failing type with its pi. Additionally
a counterexample search at r = 7 .. 10 by full automorphism enumeration (AF10.one) for every R.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj10_local_window W
Written by Opus (Claude Opus 5.5) for todo.md tasks AJ10 / AI9.
"""
from collections import defaultdict, deque
import json
from multiprocessing import Pool
from pathlib import Path
import sys

import experiments.claude_ac8_projected_rename as A
import experiments.claude_ae9_chain_asymmetry as AE9

OUT = Path('experiments/results/aj10-local-window')


def masks():
    return [m for m in range(1, 1 << len(A.CLAUSES)) if {u for i, c in enumerate(A.CLAUSES) if m >> i & 1 for _, u in c} == set(A.ROLES)]


def local_move(F, centre, w, fixed, target):
    """A signed bijection pi of B(centre, w) with the lemma's properties and pi(target) != +target, or None."""
    adj = defaultdict(set)
    for c in F:
        vs = {abs(l) for l in c}
        for v in vs:
            adj[v] |= vs - {v}
    dist = {centre: 0}
    q = deque([centre])
    while q:
        v = q.popleft()
        if dist[v] == w:
            continue
        for u in adj[v]:
            if u not in dist:
                dist[u] = dist[v] + 1
                q.append(u)
    ball = set(dist)
    sig = A.sig(F)
    inner = {frozenset(c) for c in F if all(abs(l) in ball for l in c)}
    order = sorted(ball, key=lambda v: (v not in fixed, v != target, dist[v], v))
    pos = {v: i for i, v in enumerate(order)}
    closing = defaultdict(list)                       # clauses checked once their last variable is assigned
    for c in inner:
        closing[max(pos[abs(l)] for l in c)].append(c)
    pi, used = {}, set()

    def ok(i):
        for c in closing[i]:
            if frozenset((1 if l > 0 else -1) * pi[abs(l)] for l in c) not in inner:
                return False
        return True

    def rec(i):
        if i == len(order):
            return True
        v = order[i]
        if v in fixed:
            cands = [v]
        else:
            cands = [s * u for u in ball if u not in used and dist[u] == dist[v] for s in (1, -1) if sig[s * u] == sig[v]]
            if v == target:
                cands = [c for c in cands if c != v]
        for c in cands:
            pi[v] = c
            used.add(abs(c))
            if ok(i) and rec(i + 1):
                return True
            used.discard(abs(c))
            del pi[v]
        return False

    return dict(pi) if rec(0) else None


def types(w):
    """(kind, lower, upper) for every capped type; lower = rows below the centre row (cap w + 1), upper = rows above
    (cap w + 2). a-step: centre a_j needs a_(j+1), upper >= 1; x-step: centre x_(k+1), target x_k, lower >= 1 and
    the step is needed only for k <= r - 3 (upper >= 1)."""
    out = []
    for lo in range(0, w + 2):
        for up in range(1, w + 3):
            if lo + up + 1 >= 3:
                out.append(('a', lo, up))
                if lo >= 1:
                    out.append(('x', lo, up))
    return out


def check(args):
    mask, w = args
    R = [A.CLAUSES[i] for i in range(len(A.CLAUSES)) if mask >> i & 1]
    v = A.var
    for kind, lo, up in types(w):
        r, j = lo + up + 1, lo
        F = AE9.template('F2ur', r, R)
        if kind == 'a':
            centre, target = v('a', j), v('a', j + 1)
            fixed = {v('a', i) for i in range(j + 1)} | {v('x', r - 1), v('x', r - 2)}
        else:
            centre, target = v('x', j), v('x', j - 1)
            fixed = {v('a', i) for i in range(r)} | {v('x', i) for i in range(j, r)}
        pi = local_move(F, centre, w, fixed, target)
        if pi is not None:
            return dict(mask=mask, closed=False, kind=kind, lower=lo, upper=up, r=r, row=j,
                        target_image=pi[target], moved=sorted((x, y) for x, y in pi.items() if x != y)[:12])
    return dict(mask=mask, closed=True)


def counter(args):
    import experiments.claude_af10_chain_proof_check as AF10
    mask, r = args
    x = AF10.one(('F2ur', r, mask))
    return dict(mask=mask, r=r, moved=x['moved'], capped=x['capped'], aut=x['aut'])


def main(w):
    w = int(w)
    OUT.mkdir(parents=True, exist_ok=True)
    M = masks()
    with Pool(3) as pool:
        rows = pool.map(check, [(m, w) for m in M], chunksize=20)
        cex = pool.map(counter, [(m, r) for r in (7, 8, 9, 10) for m in M], chunksize=50)
    open_ = [r for r in rows if not r['closed']]
    s = dict(w=w, sets=len(rows), closed=len(rows) - len(open_), open=len(open_), types_per_set=len(types(w)),
             open_by_type={f"{k}:{lo}:{up}": n for (k, lo, up), n in __import__('collections').Counter((r['kind'], r['lower'], r['upper']) for r in open_).items()},
             open_examples=open_[:5],
             counterexample_search={str(r): dict(sets=sum(1 for c in cex if c['r'] == r), moving=sum(1 for c in cex if c['r'] == r and c['moved']),
                                                 capped=sum(1 for c in cex if c['r'] == r and c['capped']), max_aut=max(c['aut'] for c in cex if c['r'] == r))
                                    for r in (7, 8, 9, 10)})
    (OUT / f'run_w{w}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / f'run_w{w}.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
