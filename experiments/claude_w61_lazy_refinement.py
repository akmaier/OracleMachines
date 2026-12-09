"""W61: lazy per-component refinement (no dry pass).

W26's guard runs a full extra find_pass (0.25-1.6 s on W37b's loss inputs)
to decide whether to refine every component with W13. Here there is one
pass. A component whose first-occurrence key is new but whose W26 profile
(hole size, local clause count, sorted clause lengths) was already seen is
canonicalised with W13, and so are (once) the earlier components of that
profile. If its canonical key equals an earlier component's, the new hole
references that component's class; its local is the earlier component's
local renamed by the bijection that the two canonical orders induce
(literal by literal), so its first-occurrence key equals the class key and
the certificate's ref check is the usual one. The renamed local is checked
to be the component's own clause set; otherwise the component is treated
as a new class (soundness never depends on the refinement).
The patched pass looks `capacity` up on V74 at call time (W64: W13's patch
binds V74's original capacity, so W13-refined arms never used V81's fast
one).
Measured on W37b's 1,083 inputs, V81's capacity step, 10 CPU s, trial():
  w61    this pass
  w26f   W26's guard with W64's fixed W13 patch
  w13f   always refine, W64's fixed patch
  w26    W37b's recorded W26 arm (W13's patch, original capacity)

Run from the repository root: python3 -m experiments.claude_w61_lazy_refinement
Written by Opus (Claude Opus 5.5) for todo.md task W61.
"""
from collections import Counter, defaultdict
import inspect
import json
from pathlib import Path

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w37_tighter_guard as W37
import experiments.claude_w64_capacity_binding as W64

OUT = Path('experiments/results/w61-lazy-refinement')


def numbering(vs, local):
    idx = {v: i + 1 for i, v in enumerate(vs)}
    for c in local:
        for l in c:
            idx.setdefault(abs(l), len(idx) + 1)
    return idx


def lookup(vs, local, classes, profiles, work):
    """Return (key, local) for find_pass: the class key to use and the local to store."""
    key = V74.V66.canon(vs, local)
    if key in classes:
        return key, local
    prof = (len(vs), len(local), tuple(sorted(len(c) for c in local)))
    reps = profiles[prof]
    entry = [vs, local, key, None]
    if reps:
        work['w61_canonicalised'] += 1
        mine = W13.canonical_local(vs, local)
        entry[3] = (V74.V66.canon(vs, mine), mine)
        for rep in reps:
            if rep[3] is None:
                work['w61_canonicalised'] += 1
                c = W13.canonical_local(rep[0], rep[1])
                rep[3] = (V74.V66.canon(rep[0], c), c)
            if rep[3][0] != entry[3][0]:
                continue
            a, b = numbering(rep[0], rep[3][1]), numbering(vs, mine)
            inv = {i: v for v, i in b.items()}
            phi = {v: inv[i] for v, i in a.items()}
            mapped = [tuple(phi[abs(l)] if l > 0 else -phi[abs(l)] for l in c) for c in rep[1]]
            if Counter(frozenset(c) for c in mapped) == Counter(frozenset(c) for c in local):
                work['w61_merged'] += 1
                return rep[2], mapped
            work['w61_map_mismatch'] += 1
    reps.append(entry)
    return key, local


_PATCHED = []


def lazy_find_pass():
    if _PATCHED:
        return _PATCHED[0]
    src = inspect.getsource(W13.ORIGINAL_FIND_PASS)
    for old, new in (("    holes, classes = [], {}\n",
                      "    holes, classes = [], {}\n    _w61_profiles = defaultdict(list)\n"),
                     ("        key = V66.canon(vs, local)\n",
                      "        key, local = _w61_lookup(vs, local, classes, _w61_profiles, work if work is not None else Counter())\n")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    ns = dict(V74.__dict__)
    ns['_w61_lookup'] = lookup
    ns['capacity'] = W64.late_capacity      # W64: look capacity up on V74 at call time (V81 installs its fast one)
    exec(compile(src, V74.__file__, 'exec'), ns)
    _PATCHED.append(ns['find_pass'])
    return _PATCHED[0]


def lazy(raw, work):
    from experiments.claude_safe_patch import patched
    with patched(V74, 'find_pass', lazy_find_pass()):
        return V81.route(raw, work)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = json.loads(Path('experiments/results/w37b-tighter-guard/run.json').read_text())['rows']
    w58p = Path('experiments/results/w58-linear-signature/run.jsonl')
    xs = W37.inputs()
    assert [(s, n, p) for s, n, p, _ in xs] == [(r['set'], r['name'], r['presentation']) for r in prev]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, ((s, n, p, raw), pr) in enumerate(zip(xs, prev)):
            cnf = [tuple(c) for c in raw]
            row = dict(set=s, name=n, presentation=p, w26=pr['w26'], w26_cpu=pr['w26_cpu'])
            t = V89.safe_trial(cnf, False, lazy)
            row.update(w61=t['answer'] is not None, w61_cpu=round(t['cpu_seconds'], 3), w61_wrong=t['answer'] is True,
                       canonicalised=t['work'].get('w61_canonicalised', 0), merged=t['work'].get('w61_merged', 0),
                       map_mismatch=t['work'].get('w61_map_mismatch', 0), holes=t['work'].get('v74_holes'))
            for tag, r in (('w26f', W64.guarded), ('w13f', W64.refined)):
                t = V89.safe_trial(cnf, False, r)
                row.update({tag: t['answer'] is not None, f'{tag}_cpu': round(t['cpu_seconds'], 3),
                            f'{tag}_wrong': t['answer'] is True})
            row['find_pass_original'] = V74.find_pass is W13.ORIGINAL_FIND_PASS
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    w58 = [json.loads(l) for l in w58p.open()] if w58p.exists() else []
    for r, q in zip(rows, w58):
        r['w58'], r['w58_cpu'] = q['w58'], q['w58_cpu']
    arms = ('w26', 'w26f', 'w13f', 'w61') + (('w58',) if len(w58) == len(rows) else ())
    s = {}
    for src in ('w36', 'w12', 'w27'):
        for orig in (True, False):
            g = [r for r in rows if r['set'] == src and (r['presentation'] == 'original') == orig]
            s[f'{src}|{"original" if orig else "shuffled"}'] = dict(
                n=len(g), **{a: sum(r[a] for r in g) for a in arms},
                cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in arms},
                over5={a: sum(r[f'{a}_cpu'] > 5 for r in g) for a in arms},
                canonicalised=sum(r['canonicalised'] for r in g), merged=sum(r['merged'] for r in g))
    s['all'] = dict(n=len(rows), **{a: sum(r[a] for r in rows) for a in arms},
                    cpu={a: round(sum(r[f'{a}_cpu'] for r in rows), 1) for a in arms},
                    over5={a: sum(r[f'{a}_cpu'] > 5 for r in rows) for a in arms},
                    gained_vs_w26f=sum(r['w61'] and not r['w26f'] for r in rows),
                    lost_vs_w26f=sum(r['w26f'] and not r['w61'] for r in rows),
                    map_mismatch=sum(r['map_mismatch'] for r in rows),
                    leaks=sum(not r['find_pass_original'] for r in rows), wrong=sum(r[f'{a}_wrong'] for r in rows for a in ('w61', 'w26f', 'w13f')))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
