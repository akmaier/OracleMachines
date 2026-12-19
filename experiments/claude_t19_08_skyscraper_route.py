"""T19-08: decoding the Skyscraper encoding's Latin part from blinded clauses, and a route on it.
Decoding: candidate groups = clauses of one width k >= 3 whose literals are pairwise at-most-one (AT2's test); visibility
definitions (-v v ge-literals of one cell) pass that test too, so candidates containing a literal that occurs in fewer
than 3 candidates are dropped, repeatedly; the result must be 3k^2 groups with every literal in exactly 3 (cells,
row-heights, column-heights). Exactness is checked against the canonical encoding through the blinding map.
Route: DPLL that branches only on the decoded groups (open group with fewest candidates first, literals in order) and
propagates over all clauses -- including the visibility auxiliaries -- with verifier v16's watched-literal State (add /
mark / undo); on a full group assignment with no conflict, unit propagation has fixed the auxiliaries or they are free:
the model (trail; unassigned variables false) is checked on every clause. SAT -> model; exhaustion -> 'no solution'.
Sources: AQ4 (n = 4-6), AS8 (n = 7, 8) and R19-08 (n = 9) frozen blinded sources, 10 s slice each.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_t19_08_skyscraper_route SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task T19-08.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/t19-08-skyscraper-route')


def decode(cnf):
    bins = {frozenset(c) for c in cnf if len(c) == 2}
    for k in sorted({len(c) for c in cnf if len(c) >= 3}, reverse=True):
        cand = [c for c in cnf if len(c) == k and all(frozenset((-a, -b)) in bins for i, a in enumerate(c) for b in c[i + 1:])]
        while True:
            cnt = Counter(l for c in cand for l in c)
            keep = [c for c in cand if all(cnt[l] >= 3 for l in c)]
            if len(keep) == len(cand):
                break
            cand = keep
        cnt = Counter(l for c in cand for l in c)
        if cand and len(cand) == 3 * k * k and set(cnt.values()) == {3}:
            return k, cand
    return None, None


def route(cnf):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v16 as V16
    cnf = [tuple(c) for c in cnf]
    k, groups = decode(cnf)
    if k is None:
        return 'declined', 'no Latin groups', None
    nv = max(abs(l) for c in cnf for l in c)
    st = V16.State(nv)
    for c in cnf:
        st.add(list(c))
    if st.inconsistent:
        return 'declined', dict(why='no solution', nodes=0), None
    li = lambda l: 2 * l if l > 0 else -2 * l + 1
    stats = dict(nodes=0)

    def value(l):
        return st.val[li(l)]

    def rec():
        stats['nodes'] += 1
        best = None
        for g in groups:
            if any(value(l) == 1 for l in g):
                continue
            left = [l for l in g if value(l) != -1]
            if not left:
                return False
            if best is None or len(left) < len(best):
                best = left
        if best is None:
            return True
        for l in best:
            m = st.mark()
            st.add([l])
            if not st.inconsistent and rec():
                return True
            st.undo(m)
        return False
    if not rec():
        return 'declined', dict(why='no solution', **stats), None
    model = {v: st.val[2 * v] == 1 for v in range(1, nv + 1)}
    ok = all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
    return ('SAT', dict(order=k, **stats), model) if ok else ('declined', 'model fails a clause', None)


def main(scratch, work):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v93_cdcl_slice as V93
    from experiments.claude_r19_batch1 import vm
    scratch, work = Path(scratch), Path(work)
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for res, d in (('aq4-skyscrapers', 'aq4'), ('as8-skyscrapers-large', 'as8'), ('r19-08-skyscrapers9', 'r1908')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            raw = (scratch / d / 'src' / f"{m['name']}.cnf").read_bytes()
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            t = time.process_time()
            k, groups = decode(cnf)
            dcpu = round(time.process_time() - t, 3)
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: route(cnf), 10.0)
            except V93.Slice:
                r = None
            r = r or ('timeout', None, None)
            verdict = 'SAT' if r[0] == 'SAT' else 'UNSAT' if isinstance(r[1], dict) and r[1].get('why') == 'no solution' else r[0]
            row = dict(n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], decoded_groups=len(groups) if groups else 0, decode_cpu=dcpu,
                       verdict=verdict, info=str(r[1])[:80], cpu=round(time.process_time() - t, 2))
            if r[0] == 'SAT':
                (work / f"{m['name']}.cnf").write_bytes(raw)
                (work / f"{m['name']}.model.json").write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                              true=sorted(v for v, x in r[2].items() if x))))
                row['verify_model'] = vm(work / f"{m['name']}.model.json")
            rows.append(row)
            print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
