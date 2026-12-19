"""U19-24: T19-08's Skyscraper route with stronger propagation, on AQ4 (n = 4-6), AS8 (n = 7, 8) and R19-08 (n = 9).
T19-08 decodes the Latin groups exactly and runs a DPLL over them with unit propagation on all clauses (v16 State),
which carries the visibility reasoning through the encoding's auxiliaries; it timed out from n = 6 (k = 1) on.
Added here, both sound (they remove only literals in no solution), so verdicts stay exact:
  Hall rule   T19-10's family recovery on the decoded groups (three families, 3n blocks of n x n) and Regin's
              all-different filtering per block; pruned literals are added as negative units, to a fixpoint with UP;
  probing     at the root, every open group literal is tried (unit + UP + Hall); a failing literal is added negated;
              repeated until no literal fails (as U19-14).
Branching as T19-08 (open group with fewest candidates). Each source with a 10 s slice and, to report the verdict
where it is longer, a 600 s slice; SAT models written and checked by verify_model.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_u19_24_skyscraper_hall SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task U19-24.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/u19-24-skyscraper-hall')


def route(cnf, probe=True):
    sys.path.insert(0, 'verifier')
    import verify_certificate_v16 as V16
    import experiments.claude_t19_08_skyscraper_route as T08
    import experiments.claude_t19_10_hall as H
    cnf = [tuple(c) for c in cnf]
    k, groups = T08.decode(cnf)
    if k is None:
        return 'declined', 'no Latin groups', None
    owner = defaultdict(list)
    for gi, g in enumerate(groups):
        for l in g:
            owner[l].append(gi)
    blocks = H.families(k, groups, owner)
    if blocks is None:
        return 'declined', 'no Latin families', None
    nv = max(abs(l) for c in cnf for l in c)
    st = V16.State(nv)
    for c in cnf:
        st.add(list(c))
    li = lambda l: 2 * l if l > 0 else -2 * l + 1
    value = lambda l: st.val[li(l)]
    stats = dict(nodes=0, hall_pruned=0, probes=0, probe_false=0)

    def hall():
        while not st.inconsistent:
            F = {l for l in owner if value(l) == -1}
            pruned = []
            for blk in blocks:
                r = H.regin(blk, F)
                if r is None:
                    st.inconsistent = True
                    return False
                pruned += [l for l in r if value(l) != -1]
            if not pruned:
                return True
            stats['hall_pruned'] += len(pruned)
            for l in pruned:
                st.add([-l])
                if st.inconsistent:
                    return False
        return False

    def rec():
        stats['nodes'] += 1
        if not hall():
            return False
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
    if st.inconsistent or not hall():
        return 'declined', dict(why='no solution', **stats), None
    if probe:
        changed = True
        while changed:
            changed = False
            for l in [l for l in owner if value(l) == 0]:
                if value(l) != 0:
                    continue
                stats['probes'] += 1
                m = st.mark()
                st.add([l])
                bad = st.inconsistent or not hall()
                st.undo(m)
                if bad:
                    stats['probe_false'] += 1
                    changed = True
                    st.add([-l])
                    if st.inconsistent or not hall():
                        return 'declined', dict(why='no solution', **stats), None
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
    t08 = {(r['n'], r['k'], r['kind']): r['verdict'] for r in json.loads(Path('experiments/results/t19-08-skyscraper-route/run.json').read_text())}
    rows = []
    for res, d in (('aq4-skyscrapers', 'aq4'), ('as8-skyscrapers-large', 'as8'), ('r19-08-skyscrapers9', 'r1908')):
        for m in json.loads(Path(f'experiments/results/{res}/manifest.json').read_text()):
            raw = (scratch / d / 'src' / f"{m['name']}.cnf").read_bytes()
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            row = dict(set=res, n=m['n'], k=m['k'], kind=m['kind'], truth=m['truth'], t19_08=t08.get((m['n'], m['k'], m['kind'])))
            for cap in (10.0, 600.0):
                t = time.process_time()
                try:
                    r = V93.run_slice(lambda: route(cnf), cap)
                except V93.Slice:
                    r = None
                r = r or ('timeout', None, None)
                verdict = 'SAT' if r[0] == 'SAT' else 'UNSAT' if isinstance(r[1], dict) and r[1].get('why') == 'no solution' else r[0]
                row[f'cap{int(cap)}'] = dict(verdict=verdict, info=r[1] if isinstance(r[1], dict) else str(r[1]), cpu=round(time.process_time() - t, 2))
                if r[0] == 'SAT' and 'verify_model' not in row:
                    (work / f"{m['name']}.cnf").write_bytes(raw)
                    (work / f"{m['name']}.model.json").write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                                                                  true=sorted(v for v, x in r[2].items() if x))))
                    row['verify_model'] = vm(work / f"{m['name']}.model.json")
                if verdict != 'timeout':
                    break                                         # decided within 10 s: no 600 s run needed
            rows.append(row)
            print(json.dumps(row), flush=True)
    exact = lambda v, t: v == ('SAT' if t else 'UNSAT')
    final = lambda r: r.get('cap600', r['cap10'])['verdict']
    s = dict(sources=len(rows), within_10s=sum(exact(r['cap10']['verdict'], r['truth']) for r in rows),
             within_600s=sum(exact(final(r), r['truth']) for r in rows), t19_08_within_10s=sum(exact(r['t19_08'], r['truth']) for r in rows),
             wrong=[(r['n'], r['k'], r['kind']) for r in rows if final(r) in ('SAT', 'UNSAT') and not exact(final(r), r['truth'])])
    (OUT / 'run.json').write_text(json.dumps(dict(s, rows=rows), indent=1, default=str))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
