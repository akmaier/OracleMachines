"""V25: pruned (adaptive) orientation trees.

V15's proof expands all 2^g orientation leaves. Here the tree is built
adaptively from the root: at a node with partial orientation p (a set of
groups already oriented), if source + O(p) is UP-refuted the node emits its
clause L(p) = OR of the ports O(p) disables and stops; otherwise it branches
on the unoriented group whose two children are UP-refuted most often (ties:
lowest index) and merges the two children with V15's lemmas
  L(p) v -m  for every minus port m of that group, then L(p).
A node with every group oriented but not UP-refuted is closed by one group's
cover split exactly as in V15. All lines are RUP from the original clauses;
proofs are checked by V18's watched-literal checker and, on a sample, by
F45's checker.
Inputs: V23's UNSAT sources (g = 6 … 12), V20's 218 split refutations and
F113's three (V20's per-source files). Comparator: V15's full tree
(lines, build and check CPU). Deadline arm: V2's cold 10 s harness with the
pruned proof in place of V15's (route skipped for F113's three).

Run from the repository root: python3 -m experiments.claude_v25_pruned_orientation
Written by Opus (Claude Opus 5.5) for todo.md task V25.
"""
import time
T0 = time.process_time()
from collections import Counter
from itertools import combinations
import json
import resource
import signal
import subprocess
import sys
from pathlib import Path
from statistics import median

import experiments.claude_v2_charged_proofs as V2

OUT = Path('experiments/results/claude-v25-pruned-orientation')


def pruned_proof(cnf, plus, minus, covs):
    import experiments.claude_f45_rup_proofs as F45
    import experiments.claude_v18_fast_rup as V18
    src = [tuple(c) for c in cnf]
    e = V18.Engine(src)
    g = len(plus)
    up_ref = lambda ports: e.assumptions_conflict([-q for q in ports])
    lines = []
    stats = Counter()

    def opp(gi, o):
        return minus[gi] if o == '+' else plus[gi]

    def close_leaf(off):
        L = tuple(sorted(set(off)))
        for gi in range(len(covs)):
            if not all(up_ref(list(off) + list(X)) for X in covs[gi]):
                continue
            gp = sorted({p for X in covs[gi] for p in X})
            derived = [(-a, -b) for a, b in combinations(gp, 2) if e.assumptions_conflict([a, b])]
            derived += [(-a,) for a in gp if e.assumptions_conflict([a])]
            cover_cls = [tuple(sorted(X)) for X in covs[gi]]
            sub = F45.prove(derived + cover_cls)
            if sub is None:
                continue
            for X in cover_cls:
                lines.append(tuple(sorted(set(L) | set(X))))
            lines.extend(derived)
            lines.extend(tuple(sorted(set(c) | set(L), key=abs)) for c in sub)
            stats['cover_split_leaves'] += 1
            return True
        return False

    def node(oriented, off):
        stats['nodes'] += 1
        if up_ref(off):
            lines.append(tuple(sorted(set(off))))
            stats['leaves'] += 1
            return True
        rest = [gi for gi in range(g) if gi not in oriented]
        if not rest:
            return close_leaf(off)
        best = max(rest, key=lambda gi: (sum(up_ref(off + list(opp(gi, o))) for o in '+-'), -gi))
        for o in '+-':
            if not node(oriented | {best}, off + list(opp(best, o))):
                return False
        L = tuple(sorted(set(off)))
        for m in minus[best]:
            lines.append(tuple(sorted(set(L) | {-m}, key=abs)))
        lines.append(L)
        return True

    ok = node(frozenset(), [])
    return (lines if ok else None), dict(stats)


def lists(cnf):
    """Orientation lists and per-group minimal covers without enumerating joint covers.

    Same lists as V15.orientation_lists (F17's clash pairs exist exactly when a group
    has both + and - types): plus = ports of + types, minus = ports of - types, both
    empty for a group lacking one orientation.
    """
    import experiments.claude_f17_split_certificates as C17
    import experiments.claude_f42_pinned_anchor as F42
    import experiments.claude_f67_pruned_certificates as F67
    with F42.both_sides():
        groups, sts = C17.recover(cnf)
        covs = F67.structure(cnf)[2]
    plus, minus = [], []
    for (classes, _, _), st in zip(groups, sts):
        pt = sorted({p for t, o in st['orient'].items() if o == '+' for p in classes[t]})
        mt = sorted({p for t, o in st['orient'].items() if o == '-' for p in classes[t]})
        plus.append(pt if pt and mt else [])
        minus.append(mt if pt and mt else [])
    return plus, minus, covs


def attempt(path, with_route):
    V2.STATE.update(stage='import', cpu={}, mark=T0)
    resource.setrlimit(resource.RLIMIT_CPU, (V2.LIMIT, V2.LIMIT + 2))
    signal.signal(signal.SIGXCPU, V2.on_xcpu)
    import experiments.claude_f114_union as F114
    import experiments.claude_v18_fast_rup as V18
    import experiments.cnf_two_center_router as R
    V2.stage('load')
    raw = json.loads(Path(path).read_text())['raw']
    cnf = R.physical_normalize(raw, Counter())
    if with_route:
        V2.stage('route')
        answer, _ = F114.route(raw, Counter())
        if answer is not False:
            V2.finish(dict(outcome='declined' if answer is None else 'wrong_sat'))
    V2.stage('lists')
    plus, minus, covs = lists(cnf)
    V2.stage('build')
    proof, st = pruned_proof(cnf, plus, minus, covs)
    if proof is None:
        V2.finish(dict(outcome='leaf_not_closed'))
    V2.stage('check')
    ok, _ = V18.check([tuple(c) for c in cnf], proof)
    V2.finish(dict(outcome='certified' if ok else 'rejected', lines=len(proof), **st))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f45_rup_proofs as F45
    import experiments.claude_v18_fast_rup as V18
    import experiments.claude_v23_orientation_growth as V23
    import experiments.claude_v20_proof_carrying as V20
    import experiments.cnf_two_center_router as R
    import random
    # 1. V23's UNSAT sources, regenerated in V23's order; compare with V23's full-tree numbers.
    v23 = json.loads((V23.OUT / 'run.json').read_text())['rows']
    rng = random.Random(V23.SEED)
    rows = []
    srcdir = OUT / 'sources'
    srcdir.mkdir(exist_ok=True)
    k = 0
    for fam in ('f18', 'f80', 'f101'):
        for g in (6, 8, 10, 12):
            for s in range(V23.PER):
                raw = V23.make(fam, g, rng)
                ref = v23[k]
                k += 1
                assert (ref['family'], ref['g'], ref['seed']) == (fam, g, s)
                if ref['truth'] or 'lines' not in ref:
                    continue
                cnf = R.physical_normalize(raw, Counter())
                t0 = time.process_time()
                proof, st = pruned_proof(cnf, *lists(cnf))
                t1 = time.process_time()
                ok = V18.check([tuple(c) for c in cnf], proof)[0]
                t2 = time.process_time()
                name = f'{fam}_g{g}_{s}'
                (srcdir / f'{name}.json').write_text(json.dumps(dict(raw=[list(c) for c in raw])))
                row = dict(set='v23', name=name, g=g, full_lines=ref['lines'], full_check=ref['check_cpu'],
                           lines=len(proof), build=round(t1 - t0, 2), check=round(t2 - t1, 2), accepted=ok, **st)
                if g <= 8:
                    row['f45_accepts'] = F45.check([tuple(c) for c in cnf], proof)[0]
                rows.append(row)
                print(json.dumps(row), flush=True)
    # 2. Deadline arm on V20's sources and V23's g >= 10 UNSAT sources.
    v20 = {r['name']: r for r in json.loads((V20.OUT / 'run.json').read_text())['rows']}
    targets = [(V20.SOURCES / f'{n}.json', n, r['panel'] != 'f113', r.get('lines')) for n, r in v20.items()]
    targets += [(srcdir / f'{r["name"]}.json', r['name'], False, r['full_lines']) for r in rows if r['g'] >= 10]
    with open(OUT / 'attempts.jsonl', 'w') as log:
        for path, name, with_route, full_lines in targets:
            p = subprocess.run([sys.executable, '-m', 'experiments.claude_v25_pruned_orientation', '--attempt',
                                str(path), 'route' if with_route else 'proof_only'],
                               capture_output=True, text=True, timeout=120)
            out = [l for l in p.stdout.splitlines() if l.startswith('{')]
            r = json.loads(out[-1]) if out else dict(outcome=f'crashed:rc={p.returncode}', stderr=p.stderr[-300:])
            r.update(name=name, arm='route' if with_route else 'proof_only', full_lines=full_lines)
            rows.append(dict(set='deadline', **r))
            log.write(json.dumps(r) + '\n')
            log.flush()
            print(json.dumps({k: r.get(k) for k in ('name', 'arm', 'outcome', 'cpu_total', 'lines', 'full_lines')}),
                  flush=True)
    d = [r for r in rows if r['set'] == 'deadline']
    v = [r for r in rows if r['set'] == 'v23']
    summary = dict(
        v23=[{k: r[k] for k in ('name', 'full_lines', 'lines', 'full_check', 'check', 'accepted')} for r in v],
        v23_f45_agree=all(r.get('f45_accepts', True) for r in v),
        deadline=dict(sources=len(d), outcomes=dict(Counter(r['outcome'] for r in d)),
                      lines_ratio_median=median([r['lines'] / r['full_lines'] for r in d
                                                 if r.get('lines') and r.get('full_lines')])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    if '--attempt' in sys.argv:
        i = sys.argv.index('--attempt')
        attempt(sys.argv[i + 1], sys.argv[i + 2] == 'route')
    else:
        main()
