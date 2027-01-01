"""J01-07: can a hidden-position obstruction survive other groupings? (January 1 midnight review, Section 5.)

Premises (a v b), (a v c), (b v c), (d), (b), (c) and (+-z v +-y) in all four sign combinations; a, b, c, d, z, y =
2..7. Script 1 adds (a v d), then (z), then the empty line; script 2 adds (b v d) instead of (a v d). Premise and
derived roles, their order and the terminal empty line are kept; the record set of a script is its premises and
derived lines before the empty line (12 records).

  * acceptance: both scripts pass the repository addition-only RUP checker (verifier `check_rup`), and the bare empty
    line does not;
  * both minima over all groupings and exposures: N29-09 local and N29-10 strict on both record sets;
  * the review's tree (slot-aligned, the differing addition in the same slot): at every node the full tables are
    signed-isomorphic and the internal counts agree; at node B the only legal size-three mask hides a, and the
    successful total-input counts under that mask are compared (review: six versus five);
  * hypothesis H (sufficient for transporting every mask without any model assumption): at every node some full-table
    signed isomorphism maps the source's internal positions onto the target's. Then for every hidden set H within
    the internal positions, its image is a legal hidden set and the restriction is a table isomorphism on all partial
    inputs. Checked at every node of the review's tree by brute force over signed bijections; the node where it fails
    is reported.

Writes experiments/results/j01-07-hidden/hidden.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_k28_01_single import tab
from experiments.claude_n29_09_biip import one_table, cid
from experiments.claude_n29_10_counts import one_table_strict

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j01-07-hidden'
a, b, c, d, z, y = 2, 3, 4, 5, 6, 7
PREM = [(a, b), (a, c), (b, c), (d,), (b,), (c,)] + [(s * z, t * y) for s in (1, -1) for t in (1, -1)]


def script(k):
    add = (a, d) if k == 1 else (b, d)
    return [add, (z,), ()]


def recordset(k):
    return PREM + script(k)[:-1]


def supp(rs):
    return frozenset(abs(l) for cl in rs for l in cl)


def tree_nodes():
    """Slots: 0..9 premises, 10 the differing addition, 11 the derived (z). The review's tree."""
    nodes = []
    p1 = frozenset([0, 10])            # (a v b) with the addition
    p2 = frozenset([1, 2])             # (a v c) with (b v c)
    B = p1 | p2
    nodes += [p1, p2, B]
    cur = B
    for s in (3, 4, 5):                # (d), (b), (c) successively
        cur = cur | {s}
        nodes.append(cur)
    zy = frozenset()
    for s in (6, 7, 8, 9, 11):         # four signed pairs and the derived unit, joined separately
        zy = zy | {s}
        if len(zy) > 1:
            nodes.append(zy)
    root = cur | zy
    nodes.append(root)
    return [frozenset([i]) for i in range(12)] + nodes, B


def full_class(blk):
    xs = sorted(supp(blk))
    return cid(tab(blk, xs), xs)


def internal(rs, S):
    return supp([rs[i] for i in S]) - supp([rs[i] for i in range(len(rs)) if i not in S])


def successes(blk, xs):
    def prop(lits):
        lits = set(lits)
        while True:
            ch = False
            for cl in blk:
                if any(l in lits for l in cl):
                    continue
                rest = [l for l in cl if -l not in lits]
                if not rest:
                    return False
                if len(rest) == 1:
                    lits.add(rest[0])
                    ch = True
            if not ch:
                return True
    return sum(prop([s * v for s, v in zip(bits, xs)]) for bits in itertools.product((1, -1), repeat=len(xs)))


def hypothesis_H(b1, b2, I1, I2):
    """Some signed bijection of the supports maps the full table of b1 onto that of b2 and I1 onto I2."""
    xs1, xs2 = sorted(supp(b1)), sorted(supp(b2))
    if len(xs1) != len(xs2):
        return False
    t2 = tab(b2, xs2)
    for perm in itertools.permutations(xs2):
        if {perm[xs1.index(v)] for v in I1} != set(I2):
            continue
        for sg in itertools.product((1, -1), repeat=len(xs1)):
            sig = {v: s * w for v, w, s in zip(xs1, perm, sg)}
            img = [tuple(sorted((sig[abs(l)] if l > 0 else -sig[abs(l)]) for l in cl)) for cl in b1]
            if tab(img, xs2) == t2:
                return True
    return False


def main():
    data, ok = {}, True
    acc = {f'script{k}': check_rup(PREM, script(k))[0] for k in (1, 2)}
    acc['bare_empty'] = check_rup(PREM, [()])[0]
    data['acceptance'] = acc
    ok &= acc['script1'] and acc['script2'] and not acc['bare_empty']
    print('acceptance', acc, flush=True)
    R1, R2 = recordset(1), recordset(2)
    mins = {}
    for k, R in ((1, R1), (2, R2)):
        mins[f'script{k}'] = dict(local=1 if one_table(R) else 2, strict=1 if one_table_strict(R) else 2)
        print('minima', k, mins[f'script{k}'], flush=True)
    data['minima'] = mins
    nodes, B = tree_nodes()
    rows = []
    for S in nodes:
        b1 = [R1[i] for i in sorted(S)]
        b2 = [R2[i] for i in sorted(S)]
        I1, I2 = internal(R1, S), internal(R2, S)
        full_eq = len(supp(b1)) == len(supp(b2)) and full_class(b1) == full_class(b2)
        H = full_eq and len(I1) == len(I2) and hypothesis_H(b1, b2, I1, I2)
        rows.append(dict(slots=sorted(S), full_tables_equal=full_eq, internal_counts=[len(I1), len(I2)],
                         hypothesis_H=H))
    data['tree'] = rows
    data['all_full_tables_equal'] = all(r['full_tables_equal'] for r in rows)
    data['all_counts_equal'] = all(r['internal_counts'][0] == r['internal_counts'][1] for r in rows)
    data['H_fails_at'] = [r['slots'] for r in rows if not r['hypothesis_H']]
    b1 = [R1[i] for i in sorted(B)]
    b2 = [R2[i] for i in sorted(B)]
    shared1 = supp(b1) - internal(R1, B)
    shared2 = supp(b2) - internal(R2, B)
    data['node_B'] = dict(internal_source=sorted(internal(R1, B)), internal_target=sorted(internal(R2, B)),
                          shared_source=sorted(shared1), shared_target=sorted(shared2),
                          successes_mask_source=successes(b1, sorted(shared1)),
                          successes_mask_target=successes(b2, sorted(shared2)))
    print('tree', data['all_full_tables_equal'], data['all_counts_equal'], 'H fails at', data['H_fails_at'], flush=True)
    print('node B', data['node_B'], flush=True)
    ok &= data['all_full_tables_equal'] and data['all_counts_equal']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'hidden.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
