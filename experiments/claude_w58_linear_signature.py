"""W58: linear-time two-hop signature for W37's guard.

W37b: W37's guard makes the same refinement decisions as expected but loses
26 near-budget decisions to its own cost. Its signature scans every local
clause once per hole position (quadratic in hole size). Here each clause's
auxiliary part (sorted (sign, positive / negative occurrence counts)) is
computed once and appended to the lists of the hole positions it contains:
one pass over the component. The resulting signature is identical to W37's
(checked on every row: same refinement decision).
Measured on W37b's 1,083 inputs: each guard's CPU alone (W26, W37, W58),
and V81's capacity step under the W58 guard (10 CPU s, trial()); W26 / W37
arms are W37b's rows (same inputs, same budget).

Run from the repository root: python3 -m experiments.claude_w58_linear_signature
Written by Opus (Claude Opus 5.5) for todo.md task W58.
"""
from collections import Counter
import json
from pathlib import Path
import statistics
import time

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w26_refine_guard as W26
import experiments.claude_w37_tighter_guard as W37

OUT = Path('experiments/results/w58-linear-signature')


def signature(vs, local):
    occ = Counter(l for c in local for l in c)
    pos = {v: i for i, v in enumerate(vs)}
    per = [[] for _ in vs]
    for c in local:
        aux = tuple(sorted((l > 0, occ[abs(l)], occ[-abs(l)]) for l in c if abs(l) not in pos))
        for l in c:
            i = pos.get(abs(l))
            if i is not None:
                per[i].append(aux)
    return tuple(tuple(sorted(p)) for p in per)


def needs_refinement_linear(cnf):
    keys, profiles = set(), set()

    def record(vs, local):
        if local and len(vs) >= 2:
            keys.add(V74.V66.canon(vs, local))
            profiles.add((len(vs), len(local), tuple(sorted(len(c) for c in local)), signature(vs, local)))
    ns = dict(V74.__dict__)
    ns['_w26_record'] = record
    ns['capacity'] = lambda local, vs, work: None
    exec(compile(W26.recording_find_pass(), V74.__file__, 'exec'), ns)
    ns['find_pass'](cnf, Counter())
    return len(keys) > len(profiles)


def guarded_linear(raw, work):
    cnf = [tuple(c) for c in raw]
    if needs_refinement_linear(cnf):
        work['w58_refined'] += 1
        with W13.installed():
            return V81.route(raw, work)
    return V81.route(raw, work)


def timed(f, cnf):
    t = time.process_time()
    r = f(cnf)
    return r, round(time.process_time() - t, 3)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prev = json.loads(Path('experiments/results/w37b-tighter-guard/run.json').read_text())['rows']
    xs = W37.inputs()
    assert [(s, n, p) for s, n, p, _ in xs] == [(r['set'], r['name'], r['presentation']) for r in prev]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (s, n, p, raw), pr in zip(xs, prev):
            cnf = [tuple(c) for c in raw]
            row = dict(set=s, name=n, presentation=p, w26=pr['w26'], w26_cpu=pr['w26_cpu'], w37=pr['w37'], w37_cpu=pr['w37_cpu'])
            row['w26_refines'], row['guard_w26_cpu'] = timed(W26.needs_refinement, cnf)
            row['w37_refines'], row['guard_w37_cpu'] = timed(W37.needs_refinement_tight, cnf)
            row['w58_refines'], row['guard_w58_cpu'] = timed(needs_refinement_linear, cnf)
            row['find_pass_original'] = V74.find_pass is W13.ORIGINAL_FIND_PASS
            t = V89.safe_trial(cnf, False, guarded_linear)
            row['w58'], row['w58_cpu'], row['w58_wrong'] = t['answer'] is not None, round(t['cpu_seconds'], 3), t['answer'] is True
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for src in ('w36', 'w12', 'w27'):
        for orig in (True, False):
            g = [r for r in rows if r['set'] == src and (r['presentation'] == 'original') == orig]
            s[f'{src}|{"original" if orig else "shuffled"}'] = dict(
                n=len(g), **{f'{a}_refines': sum(r[f'{a}_refines'] for r in g) for a in ('w26', 'w37', 'w58')},
                **{a: sum(r[a] for r in g) for a in ('w26', 'w37', 'w58')},
                cpu={a: round(sum(r[f'{a}_cpu'] for r in g), 1) for a in ('w26', 'w37', 'w58')},
                guard_cpu={a: round(sum(r[f'guard_{a}_cpu'] for r in g), 1) for a in ('w26', 'w37', 'w58')})
    s['all'] = dict(n=len(rows), **{a: sum(r[a] for r in rows) for a in ('w26', 'w37', 'w58')},
                    cpu={a: round(sum(r[f'{a}_cpu'] for r in rows), 1) for a in ('w26', 'w37', 'w58')},
                    guard_cpu={a: round(sum(r[f'guard_{a}_cpu'] for r in rows), 1) for a in ('w26', 'w37', 'w58')},
                    guard_median_ratio_w58_w26=round(statistics.median(r['guard_w58_cpu'] / max(r['guard_w26_cpu'], 1e-3)
                                                                       for r in rows), 3),
                    decision_mismatch_w58_w37=sum(r['w58_refines'] != r['w37_refines'] for r in rows),
                    leaks=sum(not r['find_pass_original'] for r in rows),
                    wrong=sum(r['w58_wrong'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
