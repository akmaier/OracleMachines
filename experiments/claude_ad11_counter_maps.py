"""AD11: which hole encodings admit AC7's RUP-only transport from sinz? Bubble and commander against the prefix counter.

AC7 transported a sinz hole proof to order holes through phi: sinz a(i, j) ("at least j + 1 of v_0 .. v_i") -> the
target's auxiliary with the same meaning. Here the target's auxiliaries are characterised semantically: every bubble
(V72.enc_bubble) and commander (V72.enc_commander) clause is upward Horn in the auxiliaries (a -> mx, b -> mx, a and b ->
mn; subsets -> c_j; prev and c -> R), so each auxiliary has a least-model value, a monotone function of the inputs. Its
fingerprint = its least-model values on a fixed sample of input vectors (all weights near every threshold, seed
'ad11'). Among auxiliaries with the same fingerprint, the one directly implied (binary clause) by phi(a(i - 1, j)) is
preferred (the comparator's running maximum); a greedy per-clause RUP search against the local clauses alone was tried
and is too strict (the lifted proof checks each mapped clause with the earlier ones as lemmas), see the doc. Impossible counts (j > i, constant false) are mapped to the target's forced-false variable (its final unit),
since a variable that is merely never true in the least model is not RUP-false. phi maps sinz a(i, j) to a target auxiliary (or input literal) with the same fingerprint as the threshold
function th(i, j) = [#true among v_0 .. v_i >= j + 1]; a sinz auxiliary with no match is an obstruction candidate for
every function-preserving map.
For a complete phi, the lifted proof (AC7.transport's recipe: phi(sinz local) as RUP lines, then phi(sinz proof) with
the counter shifted to the target's top) is checked by RUP against the target hole's local clauses + v4's counter.
For an incomplete phi, the obstruction is reported concretely: the first sinz local clause whose image cannot be
formed, and a semantic argument that no literal of the target computes th(i, j) (none has its fingerprint, and the
fingerprint is a necessary condition for any literal equivalent to th(i, j) on the least model).
Grid: k = 2, 3 and n = 20, 48 (m = k n + 1), the sinz proof from W42 (X46.certificate), target hole over the same lits.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ad11_counter_maps
Written by Opus (Claude Opus 5.5) for todo.md task AD11.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_ac7_encoding_transport as AC7

OUT = Path('experiments/results/ad11-counter-maps')


def target_hole(enc, lits, k, top):
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    fn = V72.enc_bubble if enc == 'bubble' else V72.enc_commander
    return [tuple(c) for c in fn(list(lits), k, V62.Fresh(top))]


def samples(m, k, rng):
    out = []
    for _ in range(600):
        w = rng.randrange(0, 2 * k + 3)
        on = set(rng.sample(range(m), min(w, m)))
        out.append([i in on for i in range(m)])
    for _ in range(200):
        p = rng.random()
        out.append([rng.random() < p * 3 * k / m for _ in range(m)])
    return out


def least_model(lits, local, x):
    """Upward Horn propagation from the inputs: an auxiliary is true iff forced."""
    val = {v: b for v, b in zip(lits, x)}
    changed = True
    while changed:
        changed = False
        for c in local:
            pos = [l for l in c if l > 0 and l not in val and abs(l) not in val]
            if len(pos) != 1:
                continue
            if all((abs(l) in val and val[abs(l)] is True) for l in c if l < 0):
                val[pos[0]] = True
                changed = True
    return val


def fingerprints(lits, local, xs):
    auxs = sorted({abs(l) for c in local for l in c} - set(lits))
    fp = {v: [] for v in auxs}
    for x in xs:
        val = least_model(lits, local, x)
        for v in auxs:
            fp[v].append(bool(val.get(v, False)))
    return {v: tuple(b) for v, b in fp.items()}


def run_one(enc, k, n):
    P = AC7.family_proof('sinz', k, n)
    lits = P['lits']
    m = len(lits)
    top = max([abs(l) for c in P['local'] for l in c] + [abs(l) for l in lits])
    local = target_hole(enc, lits, k, top)
    xs = samples(m, k, random.Random(f'ad11:{k}:{n}'))
    t0 = time.process_time()
    fp = fingerprints(lits, local, xs)
    by_fp, all_fp = {}, {}
    for v, f in fp.items():
        by_fp.setdefault(f, v)
        all_fp.setdefault(f, []).append(v)
    succ = {}                                            # x -> {y : (-x v y) in the target}
    for c in local:
        if len(c) == 2 and c[0] < 0 < c[1]:
            succ.setdefault(-c[0], set()).add(c[1])
        elif len(c) == 2 and c[1] < 0 < c[0]:
            succ.setdefault(-c[1], set()).add(c[0])
    sys.path.insert(0, "verifier")
    import verify_certificate as V1
    eng = V1.RUP(V1.normalize([list(c) for c in local]))

    def rup1(line):
        return eng.implied(line)
    la = AC7.layout(lits, P['local'])
    phi, missing = {}, []
    forced_false = next((-c[0] for c in local if len(c) == 1 and c[0] < 0), None)   # the target's final unit
    for (i, j), v in sorted(la.items()):
        th = tuple(sum(x[:i + 1]) >= j + 1 for x in xs)
        if not any(th) and j > i and forced_false is not None:      # an impossible count: map to a forced-false variable
            phi[v] = forced_false
            continue
        if j == 0 and i == 0:
            phi[v] = lits[0]                                 # a(0, 0) is exactly v_0
            continue
        w = by_fp.get(th)
        prev = phi.get(la.get((i - 1, j)))
        if w is not None and prev is not None:            # tie-break: the candidate directly implied by the previous one
            direct = [c for c in all_fp[th] if c in succ.get(prev, ())]
            if direct:
                w = direct[0]
        if w is None:
            missing.append([i, j])
        else:
            phi[v] = w
    row = dict(enc=enc, k=k, n=n, m=m, sinz_aux=len(la), target_aux=len(fp), matched=len(phi), missing=len(missing),
               missing_first=missing[:6], fingerprint_cpu=round(time.process_time() - t0, 3))
    if not missing:
        lifted, info = transport_phi(P, lits, local, phi, top)
        ok, why, cpu = AC7.check_hole(lits, local, k, lifted)
        row.update(lifted_ok=ok, why=str(why)[:80], lines=len(lifted), check_cpu=cpu)
        if not ok:                                         # is the first non-RUP mapped local clause even implied?
            import experiments.claude_v89_fast_cdcl as V89
            import ast
            bad = ast.literal_eval(str(why).split('lemma not RUP: ', 1)[1])   # the checker's first failing line
            row['failing_line_index'] = next(t for t, c in enumerate(lifted) if sorted(c) == sorted(bad))
            row['failing_line_is_mapped_local'] = row['failing_line_index'] < len(P['local'])
            st, model = V89.cdcl([list(c) for c in local] + [[-l] for l in bad], Counter())
            row['failing_mapped_clause'] = bad
            row['clause_implied_by_target'] = st == 'UNSAT'
            if st == 'SAT':
                row['countermodel'] = 'a model of the target hole (inputs within capacity) falsifying the mapped clause'
        for kk in (k - 1, k + 1):
            if kk >= 1:
                ok2, why2, _ = AC7.check_hole(lits, local, kk, lifted)
                row[f'claimed_at_k={kk}'] = 'accepted' if ok2 else 'rejected'
    else:
        i, j = missing[0][:2]
        why = missing[0][2] if len(missing[0]) > 2 else 'no auxiliary (or input) with that least-model function'
        row['obstruction'] = f'{enc} hole, th({i}, {j}) = [>= {j + 1} of v_0..v_{i}]: {why}'
        row['missing_kinds'] = dict(Counter('no RUP-consistent candidate' if len(x) > 2 else 'no function match' for x in missing))
    return row


def transport_phi(P, lits, local, phi, top_unused):
    src_top = max([abs(l) for c in P['local'] for l in c] + [abs(l) for l in P['lits']])
    dst_top = max([abs(l) for c in local for l in c] + [abs(l) for l in lits])
    full = {v: v for v in P['lits']}
    full.update(phi)
    mp = lambda l: (1 if l > 0 else -1) * (full[abs(l)] if abs(l) <= src_top else abs(l) - src_top + dst_top)
    return [[mp(l) for l in c] for c in P['local']] + [[mp(l) for l in c] for c in P['proof']], {}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for enc in ('bubble', 'commander'):
        for k in (2, 3):
            for n in (20, 48):
                r = run_one(enc, k, n)
                rows.append(r)
                print(json.dumps(r), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


if __name__ == '__main__' and len(sys.argv) == 1:
    main()


def exact_obstruction(enc, k, n):
    """Necessary condition on phi(a(i, k-1)) for EVERY RUP-only map (not only function-preserving ones). On inputs of
    weight <= k the target's least model is a model of the hole (Horn upward clauses; the final at-most clause holds),
    so every clause implied by the target's local clauses holds there. The mapped sinz clauses force, for l = phi(a(i,
    k-1)) (an input or an auxiliary taken positively; a negated auxiliary is never forced true in the least model):
      lower  (chain of upward clauses from the inputs): l is true in the least model whenever th(i, k-1) holds
      upper  (-v_(i+1) v -a(i, k-1)): l is false in the least model whenever v_(i+1) is true (weight <= k)
    Every input of weight <= k is enumerated exactly. Returns the positions i with no literal meeting both."""
    from itertools import combinations
    P = AC7.family_proof('sinz', k, n)
    lits = P['lits']
    m = len(lits)
    top = max([abs(l) for c in P['local'] for l in c] + [abs(l) for l in lits])
    local = target_hole(enc, lits, k, top)
    xs = [[i in on for i in range(m)] for w in range(k + 1) for on in map(set, combinations(range(m), w))]
    fp = fingerprints(lits, local, xs)
    fp.update({v: tuple(x[i] for x in xs) for i, v in enumerate(lits)})
    bad = []
    for i in range(m - 1):
        th = [sum(x[:i + 1]) >= k for x in xs]
        nxt = [x[i + 1] for x in xs]
        ok = any(all((not t or f) and (not nx or not f) for t, nx, f in zip(th, nxt, F)) for F in fp.values())
        if not ok:
            bad.append(i)
    return dict(enc=enc, k=k, n=n, m=m, inputs_enumerated=len(xs), positions=m - 1, positions_without_literal=len(bad), first=bad[:8])


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'exact':
    rows = [exact_obstruction(e, k, 20) for e in ('commander', 'bubble') for k in (2, 3)]
    for r in rows:
        print(json.dumps(r))
    (OUT / 'exact.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
