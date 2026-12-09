"""W37: tighter refinement guard.

W36: W26's guard (more first-occurrence keys than profiles) fires on
alternating forward / reversed Sinz originals, where refinement cannot merge
classes. Tighter profile: W26's (hole size, local clause count, sorted
clause lengths) plus a POSITIONAL two-hop hole signature -- for each hole
position (hole variables are sorted, so clause order does not change it),
the sorted multiset over its local clauses of the (sign, positive / negative
occurrence counts) of the clause's auxiliary literals. (A one-hop signature
-- the hole literal's own occurrence counts -- was tried first: forward and
reversed Sinz give identical counts, so it cannot separate them.)
Refine iff keys outnumber these tighter profiles.
Arms (V81's capacity step alone, 10 CPU s, trial()): w26 (W26's guard),
w37 (this guard). Inputs: W36's 24 constructions; W12's 75 originals +
750 shuffles (W13 / W26 panel); W27's 234 held-out presentations.

Run from the repository root: python3 -m experiments.claude_w37_tighter_guard [--b]
  (--b: W37b, the rerun under claude_safe_patch, with a per-row leak detector)
Written by Opus (Claude Opus 5.5) for todo.md task W37.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w26_refine_guard as W26

import sys
OUT = Path('experiments/results/w37b-tighter-guard' if '--b' in sys.argv else 'experiments/results/w37-tighter-guard')


def needs_refinement_tight(cnf):
    keys, profiles = set(), set()

    def record(vs, local):
        if local and len(vs) >= 2:
            keys.add(V74.V66.canon(vs, local))
            occ = Counter(l for c in local for l in c)
            hv = set(vs)
            sig = tuple(tuple(sorted(tuple(sorted((l > 0, occ[abs(l)], occ[-abs(l)]) for l in c if abs(l) not in hv))
                                     for c in local if v in c or -v in c)) for v in vs)
            profiles.add((len(vs), len(local), tuple(sorted(len(c) for c in local)), sig))
    ns = dict(V74.__dict__)
    ns['_w26_record'] = record
    ns['capacity'] = lambda local, vs, work: None
    exec(compile(W26.recording_find_pass(), V74.__file__, 'exec'), ns)
    ns['find_pass'](cnf, Counter())
    return len(keys) > len(profiles)


def guarded_tight(raw, work):
    cnf = [tuple(c) for c in raw]
    if needs_refinement_tight(cnf):
        work['w37_refined'] += 1
        with W13.installed():
            return V81.route(raw, work)
    return V81.route(raw, work)


def inputs():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_w27_w13_heldout as W27
    import experiments.claude_w36_guard_control as W36
    out = []
    for c, rev in (('forward', False), ('alternating', True)):
        for k in (2, 3):
            for n in (8, 16, 32):
                base = [tuple(x) for x in W36.wphp_mixed(k, n, rev)]
                sh = list(base)
                random.Random(36).shuffle(sh)
                out.append(('w36', f'{c}_{k}_{n}', 'original', base))
                out.append(('w36', f'{c}_{k}_{n}', 'shuffled', sh))
    for src, insts in (('v62', V62.instances()), ('v72', V72.instances())):
        for f, k, n, raw, t in insts:
            if t or n > 32:
                continue
            base = [tuple(c) for c in raw]
            for seed in [None] + list(range(10)):
                cnf = list(base)
                if seed is not None:
                    random.Random(seed).shuffle(cnf)
                out.append(('w12', f'{f}_{k}_{n}', 'original' if seed is None else 'shuffled', cnf))
    out += [('w27', n, 'original' if p == 'original' else 'shuffled', c) for f, n, p, c in W27.items()]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for g, n, p, cnf in inputs():
            row = dict(set=g, name=n, presentation=p, find_pass_original=V74.find_pass is W13.ORIGINAL_FIND_PASS,
                       w26_refines=W26.needs_refinement(cnf),
                       w37_refines=needs_refinement_tight(cnf))
            for tag, r in (('w26', W26.guarded), ('w37', guarded_tight)):
                t = V89.safe_trial(cnf, False, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for g in ('w36', 'w12', 'w27'):
        for p in ('original', 'shuffled'):
            x = [r for r in rows if r['set'] == g and r['presentation'] == p]
            s[f'{g}|{p}'] = dict(n=len(x), w26_refines=sum(r['w26_refines'] for r in x), w37_refines=sum(r['w37_refines'] for r in x),
                                 w26=sum(r['w26'] for r in x), w37=sum(r['w37'] for r in x),
                                 cpu=dict(w26=round(sum(r['w26_cpu'] for r in x), 1), w37=round(sum(r['w37_cpu'] for r in x), 1)))
    s['leak_rows'] = sum(not r['find_pass_original'] for r in rows)
    s['alternating_originals'] = [(r['name'], r['w26_refines'], r['w37_refines']) for r in rows
                                  if r['set'] == 'w36' and r['name'].startswith('alternating') and r['presentation'] == 'original']
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
