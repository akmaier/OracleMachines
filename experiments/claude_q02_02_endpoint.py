"""Q02-02: one strict attachment on the four-position path with score one at (+,+) and two at (+,-)?

Path of the January 2 midnight review: rows (x v a), (a v b), (b v c), x = 1, a = 2, b = 3, c = 4, x and b true.
Attachments: one or two rows on x and two fresh positive pins z = 5, w = 6, satisfied by the model, up to z <-> w.
That gives 76 classes. A scratch screen (each (+,+) decision in its own process, stopped after 120 s) decided 43
of them; the other 33 are listed in UNDECIDED and are not run here. This module repeats the 43 (+,+) decisions
exactly, without a time limit, and decides (+,-) for every class with (+,+) strict score one.

Decisions: `checked` from experiments/results/cnf-opus-dec31-afternoon-review/audit.py, unchanged. It excludes by
the necessary signature check, or returns an explicit strict tree checked on all partial inputs. Each decision runs
in a separate process to bound memory.

Writes experiments/results/q02-02-endpoint/endpoint.json.
"""
from importlib import import_module
import itertools
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/q02-02-endpoint'
ROOT = Path(__file__).resolve().parent.parent

UNDECIDED = [[[-1, 5, 6]], [[-1, -5, 6]], [[-1, -5, 6], [1, 5]], [[1, -6], [1, 5, 6]], [[1, -6], [1, 5, -6]],
             [[1, -6], [1, -5, -6]], [[-1, 5, 6], [1, -6]], [[-1, -5, 6], [1, -5]], [[-1, 5], [1, 5, 6]],
             [[-1, 5], [1, -5, 6]], [[-1, 5], [-1, 5, 6]], [[-1, -5, 6], [-1, 6]], [[-1, -5, 6], [-1, 5]],
             [[1, -5, -6], [5, 6]], [[-1, 5, 6], [5, 6]], [[-1, -5, 6], [5, 6]], [[-5, 6], [1, 5, 6]],
             [[-5, 6], [1, -5, 6]], [[-5, 6], [1, 5, -6]], [[-5, 6], [1, -5, -6]], [[-5, 6], [-1, 5, 6]],
             [[-5, 6], [-1, -5, 6]], [[1, -5, -6], [1, 5, 6]], [[-1, 5, 6], [1, 5, 6]], [[-1, -5, 6], [1, 5, 6]],
             [[1, -5, -6], [1, -5, 6]], [[-1, 5, 6], [1, -5, 6]], [[-1, -5, 6], [1, -5, 6]],
             [[-1, -5, 6], [1, 5, -6]], [[-1, 5, 6], [1, -5, -6]], [[-1, -5, 6], [1, -5, -6]],
             [[-1, -5, 6], [-1, 5, 6]], [[-1, -5, 6], [-1, 5, -6]]]


def classes():
    rows = []
    for k in (2, 3):
        for sub in itertools.combinations((1, 5, 6), k):
            for sg in itertools.product((1, -1), repeat=k):
                r = tuple(v * s for v, s in zip(sub, sg))
                if any(l > 0 for l in r):
                    rows.append(r)
    cands = [[r] for r in rows] + [list(p) for p in itertools.combinations(rows, 2)]
    sw = {5: 6, 6: 5, -5: -6, -6: -5}

    def canon(c):
        a = tuple(sorted(tuple(sorted(r, key=abs)) for r in c))
        b = tuple(sorted(tuple(sorted((sw.get(l, l) for l in r), key=abs)) for r in c))
        return min(a, b)
    seen, out = set(), []
    for c in cands:
        k = canon(c)
        if k not in seen:
            seen.add(k)
            out.append([list(r) for r in k])
    return out


def record(ext, a, c):
    fresh = {(abs(l),) for r in ext for l in r if abs(l) > 4}
    return tuple(sorted(set([(1,), (2 * a,), (3,), (4 * c,), (1, 2), (2, 3), (3, 4)] + sorted(fresh)
                            + [tuple(r) for r in ext])))


def worker(ext, a, c):
    au = import_module('experiments.results.cnf-opus-dec31-afternoon-review.audit')
    rows = record(ext, a, c)
    s, tree = au.checked(rows, True)
    return dict(rows=[list(r) for r in rows], strict=s, tree=tree, checks=dict(au.stats))


def decide(ext, a, c):
    out = subprocess.run([sys.executable, '-B', '-m', 'experiments.claude_q02_02_endpoint', 'worker',
                          json.dumps(ext), str(a), str(c)], capture_output=True, text=True, cwd=ROOT, check=True)
    return json.loads(out.stdout)


def main():
    cl = classes()
    undecided = {json.dumps(e) for e in UNDECIDED}
    assert len(cl) == 76 and undecided <= {json.dumps(e) for e in cl}
    table = []
    for ext in cl:
        if json.dumps(ext) in undecided:
            continue
        pp = decide(ext, 1, 1)
        e = dict(attachment=ext, plus_plus=pp)
        if pp['strict'] == 1:
            e['plus_minus'] = decide(ext, 1, -1)
        table.append(e)
        print(ext, pp['strict'], e.get('plus_minus', {}).get('strict'), flush=True)
    wanted = [e['attachment'] for e in table if e['plus_plus']['strict'] == 1 and e['plus_minus']['strict'] == 2]
    data = dict(classes=len(cl), decided=len(table), undecided=UNDECIDED,
                plus_plus_one=sum(e['plus_plus']['strict'] == 1 for e in table),
                plus_plus_two=sum(e['plus_plus']['strict'] == 2 for e in table),
                plus_minus_two_among_plus_plus_one=sum(e.get('plus_minus', {}).get('strict') == 2 for e in table),
                wanted=wanted, table=table)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'endpoint.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print({k: v for k, v in data.items() if k not in ('table', 'undecided')}, flush=True)
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['worker']:
        print(json.dumps(worker(json.loads(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])), sort_keys=True))
        sys.exit(0)
    sys.exit(main())
