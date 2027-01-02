"""Q02-03: can a local attachment separate (+,-) from (-,-) on the four-position path?

Same path and attachment classes as Q02-02 (experiments/claude_q02_02_endpoint.py, `classes` and `record` imported
unchanged): rows (x v a), (a v b), (b v c), one or two attachment rows on x and fresh pins z = 5, w = 6, 76 classes.
The two completions share every nonunit and differ only in the sign of the unit of a.

A scratch screen (one process per decision, stopped after 120 s) decided a class at both completions or at
neither; the undecided classes are listed in UNDECIDED and not run here. For every decided class this module
  * decides the local score at (+,-) and (-,-) exactly with the unchanged `checked` of the December 31 afternoon
    audit (signature exclusion over all groupings, or an explicit tree checked on all partial inputs);
  * moves each returned local tree to the other completion (same leaves, the unit of a replaced by its opposite)
    and re-checks it there with T31-05 `check_tree`, unchanged.

Writes experiments/results/q02-03-local/local.json.
"""
import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from experiments.claude_q02_02_endpoint import classes, record

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/q02-03-local'
ROOT = Path(__file__).resolve().parent.parent
UNDECIDED_FILE = Path(__file__).resolve().parent / 'claude_q02_03_undecided.json'


def convert(rows, t):
    """checked() tree (leaf indices, exposure strings) to check_tree format (record, E)."""
    if isinstance(t, int):
        r = rows[t - 1]  # checked() numbers leaves from one
        return [list(r), sorted({abs(l) for l in r})]
    left, right, e = t
    return [convert(rows, left), convert(rows, right), sorted(int(ch) for ch in e)]


def swap_a(t):
    if len(t) == 2:
        r = t[0]
        return [[-r[0]] if len(r) == 1 and abs(r[0]) == 2 else r, t[1]]
    return [swap_a(t[0]), swap_a(t[1]), t[2]]


def a_late(t):
    """Every node holding the unit of a and (x v a), resp. (a v b), also holds the unit of x, resp. b."""
    ok = True

    def visit(n):
        nonlocal ok
        recs = [tuple(n[0])] if len(n) == 2 else visit(n[0]) + visit(n[1])
        s = set(recs)
        if (2,) in s or (-2,) in s:
            ok &= not ((1, 2) in s and (1,) not in s) and not ((2, 3) in s and (3,) not in s)
        return recs
    visit(t)
    return ok


def worker(ext, a):
    au = import_module('experiments.results.cnf-opus-dec31-afternoon-review.audit')
    from experiments.claude_t31_05_layout import check_tree
    rows = record(ext, a, -1)
    s, tree = au.checked(rows, False)
    out = dict(local=s, checks=dict(au.stats))
    if s == 1:
        t = convert(rows, tree)
        assert check_tree(list(rows), t)[0]
        other = record(ext, -a, -1)
        out['tree'] = t
        out['a_late'] = a_late(t)
        out['moved_tree_one_class'] = bool(check_tree(list(other), swap_a(t))[0])
    return out


def decide(ext, a):
    out = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_q02_03_local', 'worker', json.dumps(ext),
                          str(a)], capture_output=True, text=True, cwd=ROOT, check=True)
    return json.loads(out.stdout)


def main():
    cl = classes()
    undecided = {json.dumps(e) for e in json.loads(UNDECIDED_FILE.read_text())}
    table = []
    for ext in cl:
        if json.dumps(ext) in undecided:
            continue
        e = dict(attachment=ext, plus_minus=decide(ext, 1), minus_minus=decide(ext, -1))
        table.append(e)
        print(ext, e['plus_minus']['local'], e['minus_minus']['local'], flush=True)
    sep = [e['attachment'] for e in table if e['plus_minus']['local'] != e['minus_minus']['local']]
    moved = [e for e in table for k in ('plus_minus', 'minus_minus') if e[k]['local'] == 1]
    data = dict(classes=len(cl), decided=len(table), undecided=sorted(undecided),
                separating=sep, trees=len(moved),
                moved_trees_one_class=sum(x[k]['moved_tree_one_class'] for x in table
                                          for k in ('plus_minus', 'minus_minus') if x[k]['local'] == 1),
                a_late_trees=sum(x[k]['a_late'] for x in table for k in ('plus_minus', 'minus_minus')
                                 if x[k]['local'] == 1),
                a_late_trees_moved_one_class=sum(x[k]['a_late'] and x[k]['moved_tree_one_class'] for x in table
                                                 for k in ('plus_minus', 'minus_minus') if x[k]['local'] == 1),
                table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'local.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k not in ('table', 'undecided')}, flush=True)
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['worker']:
        print(json.dumps(worker(json.loads(sys.argv[2]), int(sys.argv[3])), sort_keys=True))
        sys.exit(0)
    sys.exit(main())
