"""P01-01: can the evening path bound fail? (January 1 evening review, Sections 1-3.)

Small exact domain for the lemma "more than 2p(p+3) positive chain units force score two under binary joins":

  * p = 1: boundary x = 1 (unit positive), private a = 2 (unit positive; the negative case is the renaming a -> -a),
    core rows any subset of the nonunit rows satisfied by the model, (x v a), (x v -a), (-x v a);
  * chain C_i = (x v z_1 v ... v z_i), i = 1..m, m <= 4, z_i = 2 + i, every sign pattern on the z units;
  * exact local minimum (N29-09 `one_table`) of every completion;
  * every value 1 gets an explicit N29-09 witness tree, re-checked by T31-05 `check_tree`, and then the
    intermediate claims of Sections 1-3 are checked node by node on that tree where W = m + 1 >= p + 4:
      - a positive z is forced on empty input (unit propagation of the node's records) iff its unit is below;
      - u = N - t - c with c nondecreasing on every upward path (c = forced positions other than positive z);
      - high nodes (exposure > W) on every upward path carry at most 2p - 1 distinct t values;
      - off the path of C_m, a node of exposure <= W holding a chain unit has exposure one.

Writes experiments/results/p01-01-path/path.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_n29_09_biip import one_table, witness
from experiments.claude_t31_05_layout import check_tree

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p01-01-path'
P = 1
CORE = [(1, 2), (1, -2), (-1, 2)]
M = 4


def completion(rows, signs):
    m = len(signs)
    chain = [tuple([1] + [3 + j for j in range(i)]) for i in range(1, m + 1)]
    units = [((3 + j) * s,) for j, s in enumerate(signs)]
    return sorted(set([(1,), (2,)] + list(rows) + chain + units))


def forced(recs):
    lits, changed = set(), True
    while changed:
        changed = False
        for c in recs:
            if any(l in lits for l in c):
                continue
            rest = [l for l in c if -l not in lits]
            if len(rest) == 1 and rest[0] not in lits:
                lits.add(rest[0])
                changed = True
    return {abs(l) for l in lits}


def claims(R, tree, signs):
    """Check the intermediate claims on one witness tree. Returns a list of failures (empty if all hold)."""
    m, W = len(signs), len(signs) + 1
    widest = tuple([1] + [3 + j for j in range(m)])
    pos = {3 + j for j, s in enumerate(signs) if s > 0}
    zs = {3 + j for j in range(m)}
    var = lambda rs: {abs(l) for c in rs for l in c}
    fails, paths = [], []

    def visit(n, path):
        if len(n) == 2:
            recs, E = [tuple(n[0])], set(n[1])
        else:
            recs, E = [], set(n[2])
            for child in n[:2]:
                recs += visit(child, path + [n])
        f = forced(recs)
        t = sum(1 for r in recs if len(r) == 1 and r[0] in pos)
        N = var(recs)
        c = len(f - pos)
        if {z for z in pos & N if z in f} != {z for z in pos if (z,) in recs}:
            fails.append('positive z forced without its unit')
        u = len(E - f)
        if u != len(N) - t - c:
            fails.append('u differs from N - t - c')
        on_path = widest in recs
        chain_unit = any(len(r) == 1 and abs(r[0]) in zs for r in recs)
        if not on_path and chain_unit and len(E) <= W and len(E) != 1:
            fails.append('low node off the widest path with a chain unit has exposure other than one')
        node = dict(t=t, c=c, high=len(E) > W)
        paths.append((path, n, node))
        n_info[id(n)] = node
        return recs

    n_info = {}
    visit(tree, [])
    for path, n, node in paths:
        chain_nodes = [n_info[id(a)] for a in reversed(path)]
        up = [node] + chain_nodes
        if any(b['c'] < a['c'] for a, b in zip(up, up[1:])):
            fails.append('c decreases upwards')
        if len({x['t'] for x in up if x['high']}) > 2 * P - 1:
            fails.append('more than 2p - 1 distinct t at high nodes')
    return sorted(set(fails))


def main():
    rows_sets = [list(s) for k in range(len(CORE) + 1) for s in itertools.combinations(CORE, k)]
    table, ok, checked = [], True, 0
    for rows in rows_sets:
        for m in range(1, M + 1):
            for signs in itertools.product((1, -1), repeat=m):
                R = completion(rows, signs)
                one = one_table(R)
                entry = dict(core=[list(r) for r in rows], signs=list(signs), positive=signs.count(1),
                             records=len(R), local=1 if one else 2)
                if one:
                    w = witness(R)
                    entry['tree_checked'] = bool(w) and check_tree(R, w)[0]
                    ok &= entry['tree_checked']
                    if m + 1 >= P + 4:
                        entry['claim_failures'] = claims(R, w, signs)
                        ok &= not entry['claim_failures']
                        checked += 1
                table.append(entry)
                print(entry, flush=True)
    most = {}
    for e in table:
        key = ' '.join(map(str, map(tuple, e['core']))) or 'none'
        if e['local'] == 1:
            prev = most.get(key)
            most[key] = e['positive'] if prev is None else max(prev, e['positive'])
        else:
            most.setdefault(key, None)
    data = dict(decisions=len(table), score_one=sum(e['local'] == 1 for e in table), trees_with_claims=checked,
                bound=2 * P * (P + 3), most_positive_with_score_one=most, all_checks=ok, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'path.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('most positive with score one', most, flush=True)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
