"""W26: cost guard for W13's refinement.

W13 (canonical local order by colour refinement) recovers 172 shuffled
inputs but doubles CPU on originals and loses two near-limit ones. Guard:
a dry pass of V74's component builder (capacity replaced by a no-op, so no
proofs are attempted) records, per component, the first-occurrence key
(V66.canon on the input order) and a cheap profile (hole size, number of
local clauses, sorted clause lengths). If there are more distinct keys than
distinct profiles, isomorphic components are probably being split by
clause order and the real pass uses W13's refined order; otherwise it uses
the input order (V74 unchanged).
Arms (V81's capacity step alone, 10 CPU s, trial()): v81, w13 (always
refine), w26 (guarded). On originals all three arms are re-run (same load);
on shuffled / renamed inputs v81 and w13 are W13's recorded results. Inputs: W13's: W12's 75 originals + 750 shuffles
and W5's growth family (original, renamed, shuffled).

Run from the repository root: python3 -m experiments.claude_w26_refine_guard
Written by Opus (Claude Opus 5.5) for todo.md task W26.
"""
from collections import Counter
import inspect
import json
from pathlib import Path

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13

OUT = Path('experiments/results/w26-refine-guard')


def recording_find_pass():
    src = inspect.getsource(W13.ORIGINAL_FIND_PASS)   # never the (possibly patched) current V74.find_pass
    old = "        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)\n"
    assert old in src
    src = src.replace(old, "        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)\n"
                           "        _w26_record(vs, local)\n")
    return src


def needs_refinement(cnf):
    keys, profiles = set(), set()

    def record(vs, local):
        if local and len(vs) >= 2:
            keys.add(V74.V66.canon(vs, local))
            profiles.add((len(vs), len(local), tuple(sorted(len(c) for c in local))))
    ns = dict(V74.__dict__)
    ns['_w26_record'] = record
    ns['capacity'] = lambda local, vs, work: None
    exec(compile(recording_find_pass(), V74.__file__, 'exec'), ns)
    ns['find_pass'](cnf, Counter())
    return len(keys) > len(profiles)


def guarded(raw, work):
    cnf = [tuple(c) for c in raw]
    if needs_refinement(cnf):
        work['w26_refined'] += 1
        with W13.installed():
            return V81.route(raw, work)
    work['w26_plain'] += 1
    return V81.route(raw, work)


def refined(raw, work):
    with W13.installed():
        return V81.route(raw, work)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows13 = [json.loads(l) for l in open('experiments/results/w13-invariant-holes/run.jsonl')]
    import random
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v88_signed_dispatch as V88
    pres = []
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                pres.append(dict(set='w12', family=f, k=k, n=n,
                                 presentation='original' if seed is None else f'shuffle{seed}', cnf=cnf))
    rng = random.Random(5005)
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp)):
        for k in (2, 3):
            for n in (8, 16, 32, 64):
                base = [tuple(c) for c in gen(k, n, False, e)]
                sh = list(base)
                rng.shuffle(sh)
                for p, cnf in (('original', base), ('renamed', V88.rename(base, f'w5:{e}:{k}:{n}:False')), ('shuffled', sh)):
                    pres.append(dict(set='w5', family=e, k=k, n=n, presentation=p, cnf=cnf))
    assert len(pres) == len(rows13)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for x, r13 in zip(pres, rows13):
            assert (x['family'], x['presentation']) == (r13['family'], r13['presentation'])
            row = {k: x[k] for k in ('set', 'family', 'k', 'n', 'presentation')}
            row.update(v81=r13['v81'], v81_cpu=r13['v81_cpu'], w13=r13['w13'], w13_cpu=r13['w13_cpu'], rerun=False)
            if x['presentation'] == 'original':         # same machine load for the cost comparison
                for a, r in (('v81', V81.route), ('w13', refined)):
                    t = V89.safe_trial(x['cnf'], False, r)
                    row[a], row[f'{a}_cpu'] = t['answer'] is not None, round(t['cpu_seconds'], 3)
                row['rerun'] = True
            t = V89.safe_trial(x['cnf'], False, guarded)
            row.update(w26=t['answer'] is not None, w26_cpu=round(t['cpu_seconds'], 3),
                       w26_refined=bool(t['work'].get('w26_refined')))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for st in ('w12', 'w5'):
        for p in ('original', 'shuffle', 'renamed'):
            g = [r for r in rows if r['set'] == st and r['presentation'].startswith(p)]
            if g:
                s[f'{st}|{p}'] = dict(n=len(g), **{a: sum(r[a] for r in g) for a in ('v81', 'w13', 'w26')},
                                      cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in ('v81', 'w13', 'w26')},
                                      refined=sum(r['w26_refined'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
