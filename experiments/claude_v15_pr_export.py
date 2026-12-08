"""V15: exporting a representative case -- PR witnesses, then an orientation-split RUP proof.

Part 1 (PR, as asked). V5: for f3_g6_10's representative cover X0, 11 of the
107 strong-kernel clauses are not RUP from source + case (units -p for p in
ports(X0)). Each kernel clause C is tried in order as RUP, else as a PR line
over F = source + case + accepted lines with witness
  spr -- C's literals set true;   upc -- that plus the UP closure of F + C;
PR condition F|not C |=_UP F|w, checked clause by clause over the clauses w
touches (checker written here; F45.propagate does unit propagation only).

Part 2 (found while doing part 1). Split on each group's ORIENTATION instead
of its cover: O(o) disables, per group g, every minus-type port (o_g = +) or
every plus-type port (o_g = -); plus / minus ports come from F17's clash
groups, recomputed from the source. If source + O(o) is UP-refuted for every
o in {+,-}^g, a pure RUP proof from the ORIGINAL clauses follows:
  leaves: for each full o, the clause L(o) = OR of the ports O(o) disables
          (RUP: all of them false is exactly O(o));
  merge:  for a prefix o' of group j, from L(o'+) and L(o'-):
            for each minus port m of group j: L(o') v -m   (RUP: m on forces
              every plus port of j off through the clash rows (-p v x),
              (-m v -x), so L(o'-) is falsified);
            then L(o')                                     (RUP: every m is
              now off, so L(o'+) is falsified);
  root:   L(empty) = the empty clause.
Checked by F45's independent RUP checker on the original clauses only -- no
router code, no kernels, no covers. Run on V2's 33 sources. Forgeries on the
first: one leaf dropped; one merge lemma dropped; the root's last merge
replaced by an unjustified empty clause -- each must be rejected.

Run from the repository root: python3 -m experiments.claude_v15_pr_export
Written by Opus (Claude Opus 5.5) for todo.md task V15.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import time

import experiments.claude_f17_split_certificates as C17
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f45_rup_proofs as F45
import experiments.claude_f67_pruned_certificates as F67
import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v15-pr-export')
NAME = 'f3_g6_10'


def up(clauses, assign):
    return F45.propagate(clauses, assign)


def is_rup(F, C):
    return up(F, {abs(l): l < 0 for l in C}) is None


def index(F):
    occ = {}
    for i, c in enumerate(F):
        for l in c:
            occ.setdefault(l, []).append(i)
    return occ


def pr_check(F, occ, C, w):
    """F|not C |=_UP F|w."""
    alpha = {abs(l): l < 0 for l in C}
    if not any(w.get(abs(l)) == (l > 0) for l in C):
        return False, 'witness does not satisfy C'
    touched = {i for v, b in w.items() for i in occ.get(-v if b else v, ())}
    for i in sorted(touched):
        D = F[i]
        if any(w.get(abs(l)) == (l > 0) for l in D):
            continue
        a, sat = dict(alpha), False
        for l in D:
            if abs(l) in w:
                continue
            if a.get(abs(l)) == (l > 0):
                sat = True
                break
            a[abs(l)] = l < 0
        if sat:
            continue
        if up(F, a) is not None:
            return False, f'clause of F|w not implied by UP: {list(D)}'
    return True, 'pr'


def part1(cnf):
    src = [tuple(c) for c in cnf]
    with F42.both_sides():
        groups, sts, covs, group_of, tables = F67.structure(cnf)
        ports = [p for c in covs for p in c[0]]
        kernel = [tuple(c) for c in C17.strong_kernel(cnf, ports)]
    F = src + [(-p,) for p in ports]
    occ = index(F)
    lines, kinds = [], Counter()
    for C in kernel:
        if is_rup(F, C):
            kind = 'rup'
        else:
            w = {abs(l): l > 0 for l in C}
            ok, why = pr_check(F, occ, C, w)
            kind = 'pr_spr' if ok else None
            if not ok:
                closure = up(F + [C], {}) or {}
                w2 = dict(closure)
                w2.update(w)
                ok2, why2 = pr_check(F, occ, C, w2)
                kind = 'pr_upc' if ok2 else None
                if not ok2:
                    lines.append(dict(clause=list(C), accepted=False, spr=why, upc=why2))
                    kinds['rejected'] += 1
                    continue
        kinds[kind] += 1
        lines.append(dict(clause=list(C), accepted=True, kind=kind))
        F.append(C)
        for l in C:
            occ.setdefault(l, []).append(len(F) - 1)
    return dict(kernel_clauses=len(kernel), kinds=dict(kinds), refuted_after_lines=up(F, {}) is None,
                first_rejected=[l for l in lines if not l['accepted']][:2])


def orientation_lists(cnf):
    with F42.both_sides():
        groups = F67.C17_groups_and_covers(cnf)['groups']
    plus = [sorted({p for pr in g for p in pr['plus']}) for g in groups]
    minus = [sorted({m for pr in g for m in pr['minus']}) for g in groups]
    return plus, minus


def orientation_proof(cnf, plus, minus):
    """RUP lines (tuples) ending with (), or None if some leaf is not UP-refuted."""
    src = [tuple(c) for c in cnf]
    g = len(plus)
    off = lambda o: [q for gi, x in enumerate(o) for q in (minus[gi] if x == '+' else plus[gi])]
    lines = []
    for o in product('+-', repeat=g):
        if up(src, {q: False for q in off(o)}) is not None:
            return None, ''.join(o)
        lines.append(tuple(sorted(set(off(o)))))
    for j in range(g - 1, -1, -1):
        for o in product('+-', repeat=j):
            L = tuple(sorted(set(off(o))))
            for m in minus[j]:
                lines.append(tuple(sorted(set(L) | {-m}, key=abs)))
            lines.append(L)
    assert lines[-1] == ()
    return lines, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not V2.SOURCES.exists():
        V2.prepare()
    raw, cnf = V2.load(NAME)
    out = dict(part1=part1(cnf))
    print(json.dumps(dict(part1=out['part1'])), flush=True)
    names = json.loads((V2.OUT / 'run.json').read_text())['order']
    rows, forged = [], None
    for name in names:
        raw, cnf = V2.load(name)
        t0 = time.process_time()
        plus, minus = orientation_lists(cnf)
        t1 = time.process_time()
        proof, bad_leaf = orientation_proof(cnf, plus, minus)
        t2 = time.process_time()
        row = dict(name=name, groups=len(plus), plus=[len(p) for p in plus], minus=[len(m) for m in minus],
                   lists_cpu=round(t1 - t0, 2), build_cpu=round(t2 - t1, 2))
        if proof is None:
            row.update(outcome='leaf not UP-refuted', leaf=bad_leaf)
        else:
            path = OUT / 'proofs' / f'{name}.rup'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in proof))
            src = [tuple(c) for c in cnf]
            ok, why = F45.check(src, proof)
            t3 = time.process_time()
            row.update(outcome='accepted' if ok else f'rejected: {why}', lines=len(proof),
                       bytes=path.stat().st_size, check_cpu=round(t3 - t2, 2))
            if forged is None and ok:
                leaves = 2 ** len(plus)
                forged = dict(
                    leaf_dropped=F45.check(src, proof[1:])[0] is False,
                    merge_lemma_dropped=F45.check(src, proof[:leaves] + proof[leaves + 1:])[0] is False,
                    early_empty_clause=F45.check(src, proof[:leaves] + [()])[0] is False)
                row['forgeries_rejected'] = forged
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter(r['outcome'].split(':')[0] for r in rows)
    out.update(sources=len(rows), outcomes=dict(s), forgeries=forged,
               lines_max=max((r.get('lines', 0) for r in rows), default=0),
               check_cpu_median=sorted(r['check_cpu'] for r in rows if 'check_cpu' in r)[
                   len([r for r in rows if 'check_cpu' in r]) // 2] if any('check_cpu' in r for r in rows) else None,
               rows=rows)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main()
