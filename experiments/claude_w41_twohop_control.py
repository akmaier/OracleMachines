"""W41: negative control for W37's two-hop signature.

W37's premise: components with equal (W26 profile, positional two-hop
signature) are the mergeable ones. Two checks.

(a) Equal signature, not mergeable. Weak PHP (k, n), hole j encoded by
    Sinz at-most-k over its m = kn + 1 literals in a chain order that is
    the identity with one transposition of two middle positions (a, a + d),
    middle meaning at least k + 1 from either end, where every position has
    the same two-hop signature. 'distinct': a different a per hole (no two
    holes positionally isomorphic); 'paired': holes 2i and 2i + 1 share a
    (classes of two). d = 1 (adjacent) and d = 3. Presentations: original
    and 3 clause-order shuffles.
    Ground truth per input: number of positional classes (W29's
    backtracking canonical key) against number of first-occurrence keys;
    refinement helps iff fewer classes than keys.
(b) Mergeable, unequal signature. W13 / W29 rename auxiliaries without
    changing signs, and the signature is built from signs and occurrence
    counts within the component, so it cannot differ inside a class. This
    is checked on every component: one signature per W29 class.
Arms (V81's capacity step alone, 10 CPU s, trial()): v81 (no refinement),
w26 (W26's guard), w37 (W37's guard), w13 (always refine).

Run from the repository root: python3 -m experiments.claude_w41_twohop_control
Written by Opus (Claude Opus 5.5) for todo.md task W41.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w26_refine_guard as W26
import experiments.claude_w29_canonical_search as W29
import experiments.claude_w37_tighter_guard as W37

OUT = Path('experiments/results/w41-twohop-control')


def wphp_swapped(k, n, d, paired):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
    fresh = V62.Fresh(m * n)
    lo, hi = k + 1, m - k - 2 - d          # a in [lo, hi]: both a and a + d stay in the middle
    for j in range(n):
        a = lo + ((j // 2) if paired else j) % (hi - lo + 1)
        order = list(range(m))
        order[a], order[a + d] = order[a + d], order[a]
        raw += V62.enc_sinz([x(i, j) for i in order], k, fresh)
    return raw, hi - lo + 1


def components(cnf):
    out = []
    ns = dict(V74.__dict__)
    ns['_w26_record'] = lambda vs, local: out.append((vs, local)) if local and len(vs) >= 2 else None
    ns['capacity'] = lambda local, vs, work: None
    exec(compile(W26.recording_find_pass(), V74.__file__, 'exec'), ns)
    ns['find_pass'](cnf, Counter())
    return out


def signature(vs, local):
    occ = Counter(l for c in local for l in c)
    hv = set(vs)
    return tuple(tuple(sorted(tuple(sorted((l > 0, occ[abs(l)], occ[-abs(l)]) for l in c if abs(l) not in hv))
                              for c in local if v in c or -v in c)) for v in vs)


def truth(cnf):
    keys, classes, sigs = set(), set(), defaultdict(set)
    for vs, local in components(cnf):
        keys.add(V74.V66.canon(vs, local))
        ck = V74.V66.canon(vs, W29.canonical_local_search(vs, local))
        classes.add(ck)
        sigs[ck].add(signature(vs, local))
    return dict(keys=len(keys), classes=len(classes), profiles_w37=len({s for v in sigs.values() for s in v}),
                sig_split_classes=sum(len(v) > 1 for v in sigs.values()))


ARMS = (('v81', V81.route), ('w26', W26.guarded), ('w37', W37.guarded_tight), ('w13', W26.refined))


def items():
    out = []
    for paired in (False, True):
        for d in (1, 3):
            for k in (2, 3):
                for n in (8, 16, 32):
                    base, slots = wphp_swapped(k, n, d, paired)
                    name = f'{"paired" if paired else "distinct"}_d{d}_{k}_{n}'
                    out.append((name, 'original', slots, [tuple(c) for c in base]))
                    for s in range(3):
                        sh = [tuple(c) for c in base]
                        random.Random(41 * 100 + s).shuffle(sh)
                        out.append((name, f'shuffled{s}', slots, sh))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for name, p, slots, cnf in items():
            row = dict(name=name, presentation=p, distinct_slots=slots, **truth(cnf),
                       w26_refines=W26.needs_refinement(cnf), w37_refines=W37.needs_refinement_tight(cnf))
            row['refinement_helps'] = row['classes'] < row['keys']
            for tag, r in ARMS:
                t = V89.safe_trial(cnf, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_wrong'] = t['answer'] is True
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for grp in ('distinct', 'paired'):
        for orig in (True, False):
            g = [r for r in rows if r['name'].startswith(grp) and (r['presentation'] == 'original') == orig]
            s[f'{grp}|{"original" if orig else "shuffled"}'] = dict(
                n=len(g), refinement_helps=sum(r['refinement_helps'] for r in g),
                w26_refines=sum(r['w26_refines'] for r in g), w37_refines=sum(r['w37_refines'] for r in g),
                w37_false_negative=sum(r['refinement_helps'] and not r['w37_refines'] for r in g),
                w37_false_positive=sum(r['w37_refines'] and not r['refinement_helps'] for r in g),
                **{t: sum(r[t] for r in g) for t, _ in ARMS},
                cpu={t: round(sum(r[f'{t}_cpu'] for r in g), 1) for t, _ in ARMS})
    s['sig_split_classes'] = sum(r['sig_split_classes'] for r in rows)
    s['wrong'] = sum(r[f'{t}_wrong'] for r in rows for t, _ in ARMS)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
