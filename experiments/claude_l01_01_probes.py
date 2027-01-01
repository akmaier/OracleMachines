"""L01-01: can the target move any unit or marker past the probe barriers? (January 1 morning review, Sections 3-4.)

Independent small-parameter checks of the one-attachment construction (x = 1 with true literal beta; core on x and
one private position p = 2, so N = 2 and M = N + 1 = 3; short probe (-beta v M tags), long probe (beta v 2M tags)).

  * the force table of Section 4: for every core block (every nonempty set of records of width <= 2 on {x, p}
    satisfied by x = beta, p true), its first reading (block + short + long probe) and its second reading (+ one more
    short probe), and every consistent partial input on the visible nontags (x, p): the fewest assigned tags (over all
    tag-only extensions) that newly force some tag without conflict, grouped by the value of x after core propagation
    (beta: M - 1; -beta: 2M - 1; unset: at least 3M - 1 or none);
  * slot recovery at the first short probe: with all its tags and x visible, the probe joined with the x unit has
    2^M - 1 successful total inputs, joined with a positive unit of one of its own tags 2^M, and joined with a
    nonincident unit (p) either a larger arity or, with p hidden, no visible empty-input force;
  * the tag-cancellation arithmetic: in a component the image and native tag counts are multiples of M differing by
    at most N < M, hence equal (checked for all N <= 8 with M = N + 1 and counts up to 6M);
  * the strict support induction: Delta at leaves 0, Delta_parent >= Delta_left + Delta_right at ordinary joins,
    unchanged at second readings, 0 at the top, forces Delta = 0 everywhere (exhaustive over all binary trees with up
    to 6 leaves and integer Delta assignments in [-3, 3] satisfying the constraints).

Writes experiments/results/l01-01-probes/probes.json.
"""
import itertools
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/l01-01-probes'
M = 3
P = 2


def closure(clauses, lits):
    lits = set(lits)
    while True:
        ch = False
        for c in clauses:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if not rest:
                return None
            if len(rest) == 1:
                lits.add(rest[0])
                ch = True
        if not ch:
            return lits


def blocks(beta):
    recs = []
    for w in (1, 2):
        for S in itertools.combinations((1, P), w):
            for sg in itertools.product((1, -1), repeat=w):
                c = tuple(s * v for s, v in zip(sg, S))
                if any(l == beta or l == P for l in c):
                    recs.append(c)
    return [list(b) for k in range(1, len(recs) + 1) for b in itertools.combinations(recs, k)]


def probes(beta, second):
    short = list(range(10, 10 + M))
    long_ = list(range(20, 20 + 2 * M))
    cl = [tuple([-beta] + short), tuple([beta] + long_)]
    tags = short + long_
    if second:
        s2 = list(range(30, 30 + M))
        cl.append(tuple([-beta] + s2))
        tags += s2
    return cl, tags


def min_tags(core, beta, second, inp):
    cl, tags = probes(beta, second)
    allc = core + cl
    base = closure(allc, inp)
    if base is None:
        return 'conflict', None
    xval = 'beta' if beta in base else ('-beta' if -beta in base else 'unset')
    best = None
    for k in range(0, len(tags) + 1):
        if best is not None:
            break
        for T in itertools.combinations(tags, k):
            for sg in itertools.product((1, -1), repeat=k):
                ext = [s * t for s, t in zip(sg, T)]
                r = closure(allc, list(inp) + ext)
                if r is None:
                    continue
                if any(abs(l) in tags and abs(l) not in T for l in r):
                    best = k
                    break
            if best is not None:
                break
    return xval, best


def force_table():
    res = {}
    ok = True
    for beta in (1, -1):
        for second in (False, True):
            seen = {}
            for core in blocks(beta):
                for a in itertools.product((-1, 0, 1), repeat=2):
                    inp = [s * v for s, v in zip(a, (1, P)) if s]
                    xval, m = min_tags(core, beta, second, inp)
                    if xval == 'conflict':
                        continue
                    seen.setdefault(xval, set()).add(m)
            key = f'beta{beta}_{"second" if second else "first"}'
            res[key] = {k: sorted(v, key=lambda t: (t is None, t)) for k, v in seen.items()}
            ok &= seen.get('beta', {M - 1}) == {M - 1} and seen.get('-beta', {2 * M - 1}) == {2 * M - 1}
            ok &= all(m is None or m >= 3 * M - 1 for m in seen.get('unset', set()))
    return ok, res


def successes(clauses, xs):
    return sum(closure(clauses, [s * v for s, v in zip(a, xs)]) is not None
               for a in itertools.product((1, -1), repeat=len(xs)))


def slot_recovery():
    out, ok = {}, True
    for beta in (1, -1):
        short = list(range(10, 10 + M))
        probe = tuple([-beta] + short)
        xs = sorted([1] + short)
        with_x = successes([probe, (beta,)], xs)
        with_tag = successes([probe, (short[0],)], xs)
        with_p_arity = len(set(xs) | {P})
        forced_visible = closure([probe, (P,)], []) & set(xs + [-v for v in xs])
        out[f'beta{beta}'] = dict(x_unit=with_x, own_tag_unit=with_tag, expected=[2 ** M - 1, 2 ** M],
                                  nonincident_arity=with_p_arity, nonincident_hidden_visible_forces=len(forced_visible))
        ok &= with_x == 2 ** M - 1 and with_tag == 2 ** M and with_p_arity == len(xs) + 1 and not forced_visible
    return ok, out


def cancellation():
    ok = True
    for N in range(1, 9):
        Mn = N + 1
        for a in range(0, 7):
            for b in range(0, 7):
                if abs(a * Mn - b * Mn) <= N:
                    ok &= a == b
    return ok


def delta_induction():
    """All binary trees (as parent lists) up to 6 leaves; integer Delta in [-3, 3]."""
    def shapes(n):
        if n == 1:
            return ['L']
        out = []
        for k in range(1, n):
            for a in shapes(k):
                for b in shapes(n - k):
                    out.append((a, b))
        return out

    def nodes(t):
        if t == 'L':
            return [('leaf', [])]
        la, lb = nodes(t[0]), nodes(t[1])
        return la + lb + [('join', [len(la) - 1, len(la) + len(lb) - 1])]

    bad = 0
    checked = 0
    for n in range(1, 7):
        for sh in shapes(n):
            ns = nodes(sh)
            # fix child indices to global positions
            glob, stack = [], []
            for kind, _ in ns:
                if kind == 'leaf':
                    glob.append(('leaf', []))
                    stack.append(len(glob) - 1)
                else:
                    r, l = stack.pop(), stack.pop()
                    glob.append(('join', [l, r]))
                    stack.append(len(glob) - 1)
            joins = [i for i, (k, _) in enumerate(glob) if k == 'join']
            for vals in itertools.product(range(-3, 4), repeat=len(joins)):
                d = [0] * len(glob)
                for i, v in zip(joins, vals):
                    d[i] = v
                if d[-1] != 0:
                    continue
                if all(d[i] >= d[ch[0]] + d[ch[1]] for i, (k, ch) in enumerate(glob) if k == 'join'):
                    checked += 1
                    bad += any(v != 0 for v in d)
    return bad == 0, dict(assignments_satisfying_constraints=checked, nonzero=bad)


def main():
    ok1, ft = force_table()
    print('force table', ft, flush=True)
    ok2, sr = slot_recovery()
    print('slot recovery', sr, flush=True)
    ok3 = cancellation()
    ok4, di = delta_induction()
    print('delta', di, flush=True)
    data = dict(M=M, force_table=ft, slot_recovery=sr, cancellation=ok3, delta_induction=di)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'probes.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    flags = [ok1, ok2, ok3, ok4]
    print('all checks as stated' if all(flags) else f'a check differs {flags}', flush=True)
    return 0 if all(flags) else 1


if __name__ == '__main__':
    sys.exit(main())
