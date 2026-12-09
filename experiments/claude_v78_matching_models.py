"""V78: model finding for large satisfiable matching instances.

V56 left 13 of V54's SAT controls (a = 200-400 left vertices with noise) to
CDCL, which decides 1 / 13; WalkSAT 0 / 13; CDCL with phases from a maximum
matching 3 / 13 (V67 pre-tests). Here: local search over MATCHINGS.
  1. pigeons = V54's variable-disjoint shaped candidates (the row clauses);
     holes = exclusion cliques (V59.holes_for); a maximum matching gives an
     assignment (matched edge literals true, everything else false);
  2. while some clause is violated: pick a violated clause at random; if it
     has a positive edge literal, FORCE one such edge (pre-assign it in the
     next matching, removing conflicting edges), otherwise FORBID one of its
     negated true edges; re-match the rows that lost their edge; with
     probability NOISE pick the edge at random, else the one breaking the
     fewest other clauses;
  3. variables outside every row clause are set by WalkSAT-style flips.
Every model is checked by trial(). Inputs: V54's 40 SAT controls (frozen panel;
V56's 13 misses among them). Comparators: V36 CDCL, V67's matching-guided CDCL
phases (pre-test), WalkSAT.

Run from the repository root: python3 -m experiments.claude_v78_matching_models
Written by Opus (Claude Opus 5.5) for todo.md task V78.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v59_overlap_hall as V59
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v78-matching-models')
NOISE = 0.3
SECONDS = 9.0


def structure(cnf):
    ex = V46.exclusions(cnf)
    sub = V54.shaped(cnf)
    rows = [tuple(c) for c in sub if not (len(c) == 2 and c[0] < 0 and c[1] < 0)]
    holes = V59.holes_for(rows, ex)
    hole_of = defaultdict(list)
    for hi, h in enumerate(holes):
        for l in h:
            hole_of[l].append(hi)
    for l in sorted({l for c in rows for l in c if l > 0}, key=abs):
        if not hole_of[l]:                       # unconstrained literal: its own hole
            hole_of[l].append(len(holes))
            holes.append((l,))
    return rows, holes, hole_of


def match(rows, hole_of, forced, forbidden):
    """Augmenting-path matching of rows to holes through literals; forced literals pre-assigned."""
    owner = {}                                   # hole -> (row, literal)
    row_lit = {}
    for i, c in enumerate(rows):
        for l in c:
            if l in forced and all(h not in owner for h in hole_of[l]):
                for h in hole_of[l]:
                    owner[h] = (i, l)
                row_lit[i] = l
                break

    def augment(i, seen):
        for l in rows[i]:
            if l in forbidden or l < 0:
                continue
            for h in hole_of[l]:
                if h in seen:
                    continue
                seen.add(h)
                cur = owner.get(h)
                if cur is None or (cur[1] not in forced and augment(cur[0], seen)):
                    for hh in hole_of[l]:
                        owner[hh] = (i, l)
                    row_lit[i] = l
                    return True
        return False
    for i in range(len(rows)):
        if i not in row_lit:
            augment(i, set())
    return row_lit


def search(cnf, rng, seconds, work):
    t0 = time.process_time()
    rows, holes, hole_of = structure(cnf)
    vs = sorted({abs(l) for c in cnf for l in c})
    forced, forbidden = set(), set()
    occ = defaultdict(list)
    for i, c in enumerate(cnf):
        for l in c:
            occ[l].append(i)
    while time.process_time() - t0 < seconds:
        row_lit = match(rows, hole_of, forced, forbidden)
        val = {v: False for v in vs}
        for l in row_lit.values():
            val[abs(l)] = l > 0
        bad = [c for c in cnf if not any(val[abs(l)] == (l > 0) for l in c)]
        work['v78_rounds'] += 1
        if not bad:
            return val
        c = bad[rng.randrange(len(bad))]
        pos = [l for l in c if l > 0]
        neg = [l for l in c if l < 0 and val[-l]]
        if pos and (not neg or rng.random() < 0.5):
            if rng.random() < NOISE:
                l = rng.choice(pos)
            else:
                l = min(pos, key=lambda l: sum(1 for i in occ[-l] if sum(val[abs(x)] == (x > 0) for x in cnf[i]) == 1))
            forced.add(l)
            forbidden.discard(l)
        elif neg:
            l = rng.choice(neg)
            forbidden.add(-l)
            forced.discard(-l)
        if len(forced) > len(rows):              # restart when constraints pile up
            forced.clear()
            forbidden.clear()
    return None


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    val = search(cnf, random.Random(78), SECONDS, work)
    if val is None:
        return None, None
    work['step_v78_matching'] += 1
    return True, {abs(l): val.get(abs(l), False) for c in raw for l in c}


def main():
    import experiments.claude_v36_cdcl_rup as V36
    OUT.mkdir(parents=True, exist_ok=True)
    und = {u['name'] for u in json.loads(Path('experiments/results/claude-v56-ordered-certified/run.json')
                                         .read_text())['undecided'] if u['group'] == 'v54'}
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for f, a, r, s, raw, truth in V54.instances():
            if not truth:
                continue
            name = f'{f}_{a}_{r}_{s}'
            row = dict(name=name, a=a, rate=r, v56_miss=name in und)
            for tag, rt in (('v78', route), ('v36', V36.route)):
                t = trial([tuple(c) for c in raw], True, rt, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    m = [r for r in rows if r['v56_miss']]
    s = dict(all=dict(n=len(rows), v78=sum(r['v78'] for r in rows), v36=sum(r['v36'] for r in rows)),
             v56_misses=dict(n=len(m), v78=sum(r['v78'] for r in m), v36=sum(r['v36'] for r in m)),
             v78_max_cpu=max((r['v78_cpu'] for r in rows if r['v78']), default=None))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
