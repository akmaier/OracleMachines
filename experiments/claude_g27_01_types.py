"""G27-01: interface types of RUP proof pieces, tested on an existing refutation.

A piece is a clause set D (premises plus RUP lemmas) and an interface X, the
variables a surrounding proof may share with it. Its type is the unit-propagation
closure of D restricted to X: for every consistent partial assignment A of X,
either a conflict or the set of X-literals unit propagation derives from D and A.
The research note proves that a surrounding RUP proof observes exactly this table.

Tests on the tracked Dec 16 noon refutation of random3__164_15, checked with the
unchanged verifier.verify_certificate.check_rup:
  renamed    a signed renaming of formula, proof and interface;
  different  the same proof trimmed to the lemmas its refutation uses;
  repeated   a prefix of the proof repeated in place;
  verdict    prefixes and SAT subsets with equal verdict labels but different types.
Distinguishing contexts are built from the definition and run through check_rup.

No solving: the only proof objects are the tracked proof and deterministic
rearrangements of it. Writes experiments/results/g27-01-types/types.json.
"""
import gzip
import hashlib
import itertools
import json
import random
import sys
import time
from pathlib import Path

from verifier.verify_model import read_dimacs
from verifier.verify_certificate import normalize, check_rup

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'experiments/results/cnf-opus-dec16-noon'
OUT = ROOT / 'experiments/results/g27-01-types'
IDS = ('random3__164_15', 'random3__200_22')
W = 4  # interface width for the tables


def load(sid):
    row = next(r for r in map(json.loads, (SRC / 'proof-audit.jsonl').read_text().splitlines()) if r['id'] == sid)
    raw = (SRC / 'proofs' / (sid + '.cnf')).read_bytes()
    zp = (SRC / 'proofs' / (sid + '.rup.gz')).read_bytes()
    proof = gzip.decompress(zp)
    assert hashlib.sha256(raw).hexdigest() == row['sha256']
    assert hashlib.sha256(proof).hexdigest() == row['proof_sha256']
    lines = [list(map(int, l.split()))[:-1] for l in proof.splitlines()]
    assert lines[-1] == [] and all(lines[:-1])
    return normalize(read_dimacs(raw)), lines, row


class UP:
    """Watched-literal unit propagation from an empty assignment, with reasons.

    Independent of the verifier's RUP class. Clauses are only added; every query
    starts from the empty assignment, so the watch invariant needs no repair.
    """

    def __init__(self, clauses=()):
        self.cls, self.watch, self.units = [], {}, []
        self.empty = None
        for c in clauses:
            self.add(c)

    def add(self, c):
        c = list(dict.fromkeys(c))
        if any(-l in c for l in c):
            return None
        i = len(self.cls)
        self.cls.append(c)
        if not c:
            if self.empty is None:
                self.empty = i
        elif len(c) == 1:
            self.units.append(i)
        else:
            self.watch.setdefault(c[0], []).append(i)
            self.watch.setdefault(c[1], []).append(i)
        return i

    def run(self, assume):
        """Propagate; return (val, reason, conflict). conflict is None, a clause
        index, or ('lit', l) when an assumption contradicts a derived literal."""
        val, reason, trail = {}, {}, []

        def put(l, r):
            v = val.get(abs(l))
            if v is None:
                val[abs(l)] = l > 0
                reason[abs(l)] = r
                trail.append(l)
                return True
            return v == (l > 0)

        if self.empty is not None:
            return val, reason, self.empty
        for i in self.units:
            if not put(self.cls[i][0], i):
                return val, reason, i
        for l in assume:
            if not put(l, None):
                return val, reason, ('lit', l)
        head = 0
        while head < len(trail):
            f = -trail[head]
            head += 1
            ws = self.watch.get(f, [])
            j = 0
            while j < len(ws):
                i = ws[j]
                c = self.cls[i]
                if c[0] == f:
                    c[0], c[1] = c[1], c[0]
                o = c[0]
                if val.get(abs(o)) == (o > 0):
                    j += 1
                    continue
                for k in range(2, len(c)):
                    l = c[k]
                    if val.get(abs(l)) != (l < 0):
                        c[1], c[k] = l, f
                        self.watch.setdefault(l, []).append(i)
                        ws[j] = ws[-1]
                        ws.pop()
                        break
                else:
                    if not put(o, i):
                        return val, reason, i
                    j += 1
        return val, reason, None

    def used(self, reason, conflict):
        """Clause indices in the implication graph of a conflict."""
        out, seen = set(), set()
        stack = []
        if isinstance(conflict, tuple):
            stack.append(abs(conflict[1]))
        else:
            out.add(conflict)
            stack.extend(abs(l) for l in self.cls[conflict])
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            r = reason.get(v)
            if r is not None:
                out.add(r)
                stack.extend(abs(l) for l in self.cls[r] if abs(l) != v)
        return out

    def closure(self, assume):
        val, _, conflict = self.run(assume)
        return None if conflict is not None else val


def trim(formula, proof):
    """Forward RUP check with antecedents, then keep the lemmas the refutation uses."""
    e = UP(formula)
    base, deps = len(e.cls), []
    for c in proof:
        val, reason, conflict = e.run([-l for l in c])
        assert conflict is not None, 'lemma not RUP'
        deps.append(e.used(reason, conflict))
        e.add(c)
        if not c:
            break
    need = {base + len(deps) - 1}
    for j in range(len(deps) - 1, -1, -1):
        if base + j in need:
            need |= {i for i in deps[j] if i >= base}
    return [c for j, c in enumerate(proof[:len(deps)]) if base + j in need]


def table(up, xs):
    """Interface type: for each assignment of xs in {-,0,+}^w, conflict or derived literals."""
    out = []
    for a in itertools.product((-1, 0, 1), repeat=len(xs)):
        assume = [s * x for s, x in zip(a, xs) if s]
        val = up.closure(assume)
        if val is None:
            out.append(None)
        else:
            out.append(tuple(x if val[x] else -x for x in xs if x in val and a[xs.index(x)] == 0))
    return out


def relabel(tab, xs, sigma):
    """Table of the same piece read through the interface bijection sigma (literal map on xs)."""
    pos = {x: i for i, x in enumerate(xs)}
    img = [abs(sigma[x]) for x in xs]
    order = sorted(img)
    new = {}
    for a, v in zip(itertools.product((-1, 0, 1), repeat=len(xs)), tab):
        b = [0] * len(xs)
        for x, s in zip(xs, a):
            if s:
                l = sigma[s * x]
                b[order.index(abs(l))] = 1 if l > 0 else -1
        new[tuple(b)] = None if v is None else tuple(sorted((sigma[l] for l in v), key=abs))
    return [new[b] for b in itertools.product((-1, 0, 1), repeat=len(xs))], order


def iso(t1, x1, t2, x2):
    """Signed bijections x1 -> x2 carrying table t1 to table t2."""
    found = []
    for perm in itertools.permutations(x2):
        for signs in itertools.product((1, -1), repeat=len(x1)):
            sigma = {}
            for x, y, s in zip(x1, perm, signs):
                sigma[x], sigma[-x] = s * y, -s * y
            r, order = relabel(t1, x1, sigma)
            if order == list(x2) and r == [None if v is None else tuple(sorted(v, key=abs)) for v in t2]:
                found.append({str(x): sigma[x] for x in x1})
    return found


def norm(t):
    return [None if v is None else tuple(sorted(v, key=abs)) for v in t]


def context(xs, tab_a, tab_b, fresh):
    """A context that accepts after piece a and rejects after piece b, from the first differing entry."""
    for a, va, vb in zip(itertools.product((-1, 0, 1), repeat=len(xs)), tab_a, tab_b):
        if va == vb:
            continue
        units = [[s * x] for s, x in zip(a, xs) if s]
        if va is None:
            return dict(assumption=[u[0] for u in units], kind='conflict', premises=units, lemmas=[[]])
        extra = sorted(set(va) - set(vb or ()), key=abs)
        if vb is None or not extra:
            continue
        l = extra[0]
        return dict(assumption=[u[0] for u in units], kind='derived', literal=l,
                    premises=units + [[-l, fresh], [-l, -fresh]], lemmas=[[]])
    return None


def main():
    t0 = time.process_time()
    formula, proof, row = load(IDS[0])
    nvar = max(abs(l) for c in formula for l in c)
    res = dict(source=dict(id=IDS[0], sha256=row['sha256'], proof_sha256=row['proof_sha256'],
                           clauses=len(formula), variables=nvar, lemmas=len(proof)))
    assert check_rup(formula, proof)[0]

    # A second proof of the same formula: the lemmas the refutation actually uses.
    core = trim(formula, proof)
    ok_core = check_rup(formula, core)[0]
    res['different'] = dict(original_lemmas=len(proof), trimmed_lemmas=len(core), trimmed_accepted=ok_core)
    print(f'trimmed {len(proof)} -> {len(core)} lemmas, accepted {ok_core}', flush=True)
    from verifier.verify_certificate import RUP
    fresh = nvar + 1

    def piece(lemmas):
        return UP(list(formula) + [list(c) for c in lemmas])

    def crosscheck(clauses, xs, tab):
        # conflict entries must agree with the unchanged verifier's RUP engine
        e = RUP(clauses)
        for a, v in zip(itertools.product((-1, 0, 1), repeat=len(xs)), tab):
            neg = [-s * x for s, x in zip(a, xs) if s]
            assert e.implied(neg) == (v is None), (a, v)
        return True

    def accepted(premises, lemmas):
        return check_rup(normalize(premises), lemmas)[0]

    def run_context(ctx, pa, pb):
        prem = list(formula) + ctx['premises']
        return dict(context=ctx, accepted_after_a=accepted(prem, pa + ctx['lemmas']),
                    accepted_after_b=accepted(prem, pb + ctx['lemmas']))

    # Position k: the middle-most kept lemma of width W; its prefix in each proof.
    kept_pos, j = [], 0
    for i, c in enumerate(proof):
        if j < len(core) and c == core[j]:
            kept_pos.append(i)
            j += 1
    assert j == len(core)
    kept_set = set(kept_pos)
    k = min((i for i in kept_pos if len(proof[i]) == W), key=lambda i: abs(i - len(proof) // 2))
    pk = proof[:k + 1]
    qk = [proof[i] for i in kept_pos if i <= k]
    assert qk[-1] == pk[-1]
    xs = sorted(abs(l) for l in proof[k])
    dp, dq = piece(pk), piece(qk)
    tp, tq = table(dp, xs), table(dq, xs)
    crosscheck(list(formula) + pk, xs, tp)
    crosscheck(list(formula) + qk, xs, tq)
    res['position'] = dict(k=k, lemma=proof[k], interface=xs, prefix_lemmas=len(pk), trimmed_prefix_lemmas=len(qk),
                           dropped_before_k=len(pk) - len(qk))

    # 1. Renamed proof.
    rng = random.Random(2712701)
    perm = list(range(1, nvar + 2))
    rng.shuffle(perm)
    pi = {}
    for v, w in zip(range(1, nvar + 2), perm):
        s = rng.choice((1, -1))
        pi[v], pi[-v] = s * w, -s * w
    rf = [[pi[l] for l in c] for c in formula]
    rp = [[pi[l] for l in c] for c in proof]
    rx = sorted(abs(pi[x]) for x in xs)
    rpk = rp[:k + 1]
    tr = table(UP(rf + rpk), rx)
    mapped, order = relabel(tp, xs, pi)
    unrenamed = table(UP(rf + rpk), xs)
    res['renamed'] = dict(
        seed=2712701, full_proof_accepted=accepted(rf, rp),
        renamed_proof_on_original_formula_accepted=accepted(list(formula), rp),
        interface_image=rx, table_equals_transported=(order == rx and mapped == norm(tr)),
        signed_bijections_carrying_type=len(iso(tp, xs, tr, rx)),
        same_names_without_renaming_equal=(norm(unrenamed) == norm(tp)))
    print('renamed', res['renamed'], flush=True)

    # 2. A different proof of the same formula.
    full_p = table(piece(proof), xs)
    full_q = table(piece(core), xs)
    diff = dict(prefix_tables_equal_at_conclusion=(norm(tp) == norm(tq)),
                full_tables_constant_conflict=(all(v is None for v in full_p) and all(v is None for v in full_q)))
    # Each lemma the trimmed prefix dropped: absorbed by it (no observable change) or not.
    # A clause d is absorbed by D when, for each literal l of d, unit propagation of D
    # under the negation of d minus l derives l or a conflict (the note, Lemma 2).
    absorbed, unabsorbed = [], []
    for i in range(k):
        if i in kept_set:
            continue
        d = proof[i]
        miss = None
        for l in d:
            val = dq.closure([-m for m in d if m != l])
            if val is not None and val.get(abs(l)) != (l > 0):
                miss = l
                break
        (absorbed if miss is None else unabsorbed).append((i, miss))
    diff['dropped_before_k'] = len(absorbed) + len(unabsorbed)
    diff['dropped_absorbed_by_trimmed_prefix'] = len(absorbed)
    diff['dropped_not_absorbed'] = len(unabsorbed)
    if unabsorbed:
        i, l = min(unabsorbed, key=lambda t: (len(proof[t[0]]), t[0]))
        d = proof[i]
        assume = [-m for m in d if m != l]
        ctx = dict(assumption=assume, kind='derived', literal=l,
                   premises=[[m] for m in assume] + [[-l, fresh], [-l, -fresh]], lemmas=[[]])
        diff['distinguishing'] = dict(dropped_index=i, lemma=d, interface=sorted(abs(m) for m in d),
                                      **run_context(ctx, pk, qk))
    if absorbed:
        i, _ = min(absorbed, key=lambda t: (len(proof[t[0]]), t[0]))
        diff['absorbed_example'] = dict(dropped_index=i, lemma=proof[i])
    res['different'].update(diff)
    print('different', {x: y for x, y in diff.items() if x != 'distinguishing'}, flush=True)
    print('  context', diff.get('distinguishing', {}).get('accepted_after_a'), diff.get('distinguishing', {}).get('accepted_after_b'), flush=True)

    # 3. A repeated subproof.
    rep = pk + pk + proof[k + 1:]
    trp = table(piece(pk + pk), xs)
    res['repeated'] = dict(lemmas=len(rep), accepted=accepted(list(formula), rep),
                           repeated_prefix_lemmas=2 * len(pk), table_equal=(norm(trp) == norm(tp)),
                           trimmed_then_original_prefix_equal=(norm(table(piece(qk + pk), xs)) == norm(tp)))
    print('repeated', res['repeated'], flush=True)

    # 4. Verdict labels. Two prefixes of one refutation; the empty interface; two SAT subsets.
    k1 = max(i for i in kept_pos if i < k // 2)
    p1 = proof[:k1 + 1]
    t1 = table(piece(p1), xs)
    verdict = dict(earlier_prefix=k1, earlier_prefix_table_equal=(norm(t1) == norm(tp)),
                   empty_interface=dict(prefix_k=table(dp, []), full=table(piece(proof), []), formula=table(piece([]), [])))
    if norm(t1) != norm(tp):
        ctx = context(xs, tp, t1, fresh)
        verdict['distinguishing'] = run_context(ctx, pk, p1)
    f2, proof2, row2 = load(IDS[1])
    verdict['other_refutation'] = dict(id=IDS[1], sha256=row2['sha256'], accepted_on_own=check_rup(f2, proof2)[0],
                                       accepted_on_164_15=check_rup(formula, proof2)[0],
                                       table_constant_conflict=all(v is None for v in table(UP(list(f2) + proof2), xs)))
    sat = {}
    for sid, f in ((IDS[0], formula), (IDS[1], f2)):
        sat[sid] = [c for c in f if any(l > 0 for l in c)]
    # interface: the variables of the first clause of the 164_15 subset with one positive literal
    probe = next(c for c in sat[IDS[0]] if len(c) == 3 and sum(l > 0 for l in c) == 1)
    xs3 = sorted(abs(l) for l in probe)
    sat = {sid: (sub, table(UP(sub), xs3)) for sid, sub in sat.items()}
    tabs = [norm(t) for _, t in sat.values()]
    verdict['sat_subsets'] = dict(clauses={s: len(v[0]) for s, v in sat.items()}, interface=xs3, probe_clause=probe,
                                  all_true_satisfies=all(all(any(l > 0 for l in c) for c in v[0]) for v in sat.values()),
                                  empty_interface={s: table(UP(v[0]), []) for s, v in sat.items()},
                                  tables_equal=tabs[0] == tabs[1],
                                  signed_bijections=len(iso(sat[IDS[0]][1], xs3, sat[IDS[1]][1], xs3)),
                                  tables={s: norm(v[1]) for s, v in sat.items()})
    if tabs[0] != tabs[1]:
        ctx = context(xs3, sat[IDS[0]][1], sat[IDS[1]][1], 1000)
        if ctx is None:
            ctx = context(xs3, sat[IDS[1]][1], sat[IDS[0]][1], 1000)
            order2 = (IDS[1], IDS[0])
        else:
            order2 = IDS
        verdict['sat_subsets']['distinguishing'] = dict(
            accepted_first=order2[0], context=ctx,
            accepted=[check_rup(normalize(sat[s][0] + ctx['premises']), ctx['lemmas'])[0] for s in order2])
    res['verdict'] = verdict
    print('verdict', {x: y for x, y in verdict.items() if x not in ('distinguishing', 'sat_subsets')}, flush=True)
    print('  sat', {x: y for x, y in verdict['sat_subsets'].items() if x != 'distinguishing'}, verdict['sat_subsets'].get('distinguishing', {}).get('accepted'), flush=True)
    res['tables'] = {'prefix_k': norm(tp), 'trimmed_prefix_k': norm(tq), 'earlier_prefix': norm(t1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'types.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    print(f'cpu {time.process_time() - t0:.0f}s', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
