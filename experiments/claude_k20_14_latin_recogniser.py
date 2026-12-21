"""K20-14: a Skyscraper recogniser independent of the visibility encoding. PROTOCOL FROZEN HERE BEFORE ANY RUN.
T19-08's decoder needs all 3 k^2 Latin exactly-one groups (cells, row-heights, column-heights) as clauses; Z20-22's
encoding 2 omits the row / column at-least-one clauses, so the gate fired on 0 / 12. recognise(cnf) rebuilds the Latin
square from what any Latin encoding must contain:
  1 cells     clauses of one length k whose literal pairs are all forbidden by binary clauses (-a, -b): exactly-one
              groups; keep the largest family of k^2 pairwise disjoint such groups;
  2 rook      two cell groups are 'aligned' if their literals are matched one-to-one by (-a, -b) binaries; every group
              must have 2(k - 1) aligned groups, and the aligned graph must be K_k x K_k: its k-cliques through a group
              are exactly two (its row and its column), the lines split into k pairwise disjoint rows and k columns,
              each meeting every row once;
  3 heights   union-find over the matched literal pairs gives k classes with one literal per cell;
  4 groups    the 3 k^2 Latin groups are synthesised: cells, and for each row / column and height class its k literals.
  (If the CNF already holds the full system -- 3 k^2 exactly-one groups with every literal in exactly three, as AQ4's
  encoding does -- those groups are taken as they are; steps 1-4 are for encodings that omit some of them.)
Smoke before the freeze: an encoding-2 source (n = 4) fires (16 cells, 4 rows / columns / heights) and the route returns a
checked model in 0.03 s; on AQ4's encoding the first version declined (greedy disjoint cells mixed the three families),
hence the full-system case above.
Correction after the frozen run (disclosed in the doc): AQ4's encoding has 16 further exactly-one-like groups beside the
48 Latin ones, so the full-system test now prunes groups with a literal in fewer than three groups first (T19-08's rule);
the frozen run fired on 0 / 12 AQ4 sources.
The visibility / clue encoding is never parsed. The decision then reuses U19-24's Skyscraper route (Hall pruning over
the Latin families + probing + search, unit propagation over the FULL CNF, so any clue encoding constrains it) with
T19-08's decoder replaced by recognise(); a model is checked against every clause before 'SAT'. UNSAT is not certified
(the route has no refutation output): 'declined'.
Panels: Z20-22's 12 (encoding 2) and AQ4's 12 (AQ4's encoding), sources from SCRATCH/z2022/src and SCRATCH/aq4/src with
sha256 checked against the tracked manifests. Per source: does recognise() fire (k, rows, columns, heights), equality of
its 3 k^2 groups with T19-08's where T19-08 fires, route result / CPU (8 s slice), model check, truth; 0 wrong.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_k20_14_latin_recogniser SCRATCH
Written by Opus (Claude Opus 5.5) for todo.md task K20-14.
"""
from collections import defaultdict
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/k20-14-latin-recogniser')


def recognise(cnf):
    bins = {frozenset(c) for c in cnf if len(c) == 2}
    forb = lambda a, b: frozenset((-a, -b)) in bins
    by_len = defaultdict(list)
    for c in cnf:
        if len(c) >= 3 and len(set(map(abs, c))) == len(c):
            by_len[len(c)].append(tuple(c))
    for k in sorted(by_len, reverse=True):
        eo = [c for c in by_len[k] if all(forb(a, b) for a, b in combinations(c, 2))]
        full = list(eo)                                   # corrected after the frozen run: prune as T19-08 does
        while True:
            cnt = defaultdict(int)
            for c in full:
                for l in c:
                    cnt[l] += 1
            keep = [c for c in full if all(cnt[l] >= 3 for l in c)]
            if len(keep) == len(full):
                break
            full = keep
        if full and len(full) == 3 * k * k and set(cnt[l] for c in full for l in c) == {3}:
            return k, [tuple(c) for c in full], dict(k=k, mode='full exactly-one system (3 k^2 groups, each literal in 3)', eo_clauses_found=len(eo))
        seen, cells = set(), []
        for c in eo:
            vs = {abs(l) for l in c}
            if not vs & seen:
                cells.append(c)
                seen |= vs
        if len(cells) < k * k:
            continue
        # aligned groups: perfect matching of forbidden pairs
        lit_cell = {l: i for i, c in enumerate(cells) for l in c}
        partner = defaultdict(dict)                       # partner[(i, j)][a] = b
        for bset in bins:
            a, b = tuple(bset)
            a, b = -a, -b
            if a in lit_cell and b in lit_cell and lit_cell[a] != lit_cell[b]:
                i, j = lit_cell[a], lit_cell[b]
                partner[(i, j)][a] = b
                partner[(j, i)][b] = a
        aligned = defaultdict(set)
        for (i, j), m in partner.items():
            if len(m) == k and len(set(m.values())) == k:
                aligned[i].add(j)
        cand = [i for i in range(len(cells)) if len(aligned[i]) == 2 * (k - 1)]
        if len(cand) != k * k:
            continue
        cs = set(cand)
        lines = set()
        for i in cand:
            nb = aligned[i] & cs
            # split neighbours into the two cliques
            for j in nb:
                clique = {i, j} | {x for x in nb if x != j and x in aligned[j]}
                if len(clique) == k and all(y in aligned[x] for x, y in combinations(clique, 2)):
                    lines.add(frozenset(clique))
        if len(lines) != 2 * k:
            continue
        L = sorted(lines, key=sorted)
        r0 = L[0]
        rows = [l for l in L if l == r0 or not (l & r0)]
        cols = [l for l in L if l not in rows]
        if len(rows) != k or len(cols) != k or any(len(r & c) != 1 for r in rows for c in cols):
            continue
        parent = {l: l for i in cand for l in cells[i]}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i in cand:
            for j in aligned[i]:
                for a, b in partner[(i, j)].items():
                    parent[find(a)] = find(b)
        classes = defaultdict(list)
        for i in cand:
            for l in cells[i]:
                classes[find(l)].append(l)
        H = list(classes.values())
        if len(H) != k or any(len(h) != k * k for h in H):
            continue
        hcls = {l: hi for hi, h in enumerate(H) for l in h}
        groups = [tuple(cells[i]) for i in cand]
        for line in rows + cols:
            for hi in range(k):
                groups.append(tuple(l for i in sorted(line) for l in cells[i] if hcls[l] == hi))
        if any(len(g) != k for g in groups):
            continue
        return k, groups, dict(k=k, cells=len(cand), rows=k, cols=k, heights=k, eo_clauses_found=len(eo))
    return None, None, dict(why='no Latin square of exactly-one cells with rook alignment')


def decide(cnf):
    import experiments.claude_t19_08_skyscraper_route as T08
    import experiments.claude_u19_24_skyscraper_hall as U24
    k, groups, info = recognise(cnf)
    if k is None:
        return 'declined', info, None
    orig = T08.decode
    T08.decode = lambda c: (k, groups)
    try:
        res = U24.route(cnf)
    finally:
        T08.decode = orig
    return res[0], dict(info, route=res[1] if not isinstance(res[1], str) else dict(why=res[1])), res[2]


def main(scratch):
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_t19_08_skyscraper_route as T08
    import experiments.claude_v93_cdcl_slice as V93
    S = Path(scratch)
    panels = [('Z20-22 encoding 2', S / 'z2022' / 'src', 'experiments/results/z20-22-skyscraper-enc2/manifest.json'),
              ('AQ4 encoding', S / 'aq4' / 'src', 'experiments/results/aq4-skyscrapers/manifest.json')]
    rows = []
    for panel, d, mp in panels:
        for m in json.loads(Path(mp).read_text()):
            raw = (d / f"{m['name']}.cnf").read_bytes()
            assert hashlib.sha256(raw).hexdigest() == m['sha256'], m['name']
            cnf = [tuple(c) for c in VM.read_dimacs(raw)]
            t = time.process_time()
            k, groups, info = recognise(cnf)
            rec_cpu = round(time.process_time() - t, 3)
            tk, tg = T08.decode(cnf)
            same = None if tk is None or k is None else {frozenset(g) for g in groups} == {frozenset(g) for g in tg}
            t = time.process_time()
            try:
                r = V93.run_slice(lambda: decide(cnf), 8.0)
            except (V93.Slice, TimeoutError):
                r = None
            cpu = round(time.process_time() - t, 3)
            res, rinfo, model = r if r else ('timeout', None, None)
            ok = None
            if res == 'SAT':
                ok = all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf)
            truth = m.get('truth')
            rows.append(dict(panel=panel, name=m['name'], n=m.get('n'), k_clue=m.get('k'), kind=m.get('kind'), truth=truth,
                             fires=k is not None, recognise=info, recognise_cpu=rec_cpu, t19_08_fires=tk is not None, same_groups_as_t19_08=same,
                             result=res, cpu=cpu, model_checked=ok, wrong=(res == 'SAT' and truth is False) or (res == 'SAT' and ok is False),
                             route_info=rinfo.get('route') if isinstance(rinfo, dict) else None))
            print(json.dumps(rows[-1]), flush=True)
    summ = {}
    for panel, _, _ in panels:
        rs = [r for r in rows if r['panel'] == panel]
        summ[panel] = dict(sources=len(rs), fires=sum(r['fires'] for r in rs), t19_08_fires=sum(r['t19_08_fires'] for r in rs),
                           same_groups=sum(r['same_groups_as_t19_08'] is True for r in rs),
                           sat_decided=sum(r['result'] == 'SAT' and r['model_checked'] for r in rs), sat_sources=sum(r['truth'] is True for r in rs),
                           unsat_declined=sum(r['truth'] is False and r['result'] != 'SAT' for r in rs), unsat_sources=sum(r['truth'] is False for r in rs),
                           wrong=sum(r['wrong'] for r in rs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summ, rows=rows), indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
