"""W16: cheaper variants of the RUP exclusion pre-pass.

V100's pre-pass (used by V98's eo_xor_rup, V109, W8 / W8b) accepts a clause
c (2 <= |c| <= 40, distinct variables) as an exactly-one group iff every
pair a, b of its literals is excluded: (-a v -b) is a source clause or unit
propagation from {a, b} conflicts. One propagation per pair; V106 measured
it at up to 10 s on V38 / V67 inputs. Variants:
  full       V100.prepass_groups (comparator)
  memo       the same test, pair results cached across clauses (identical output)
  closure    one propagation per literal: S(a) = literals implied by a (or
             'conflict'); a pair is excluded iff the binary clause is present,
             -b in S(a), -a in S(b), or either literal fails alone. Sound
             (each such pair is UP-excluded) but incomplete: a conflict that
             needs a and b together is missed
  closure+   closure, then the full pair test only for pairs closure leaves
             open (identical output to full)
  short      full, restricted to clauses of length <= 12
Inputs:
  cost       the 150 inputs with the largest eo_xor pre-pass CPU in V106's
             run.jsonl, plus 150 others sampled from it (seed 16)
  decisions  V98's, V109's and W8b's fresh encoded mod-q instances (UNSAT)
Measured per input: groups found (set equality with full), the eo_xor
decision (V40.solve over the groups; parity families) and the eo_modq
decision (V109.find with the variant's groups; mod-q families), CPU of the
group computation (10 s cap per variant per input).

Run from the repository root: python3 -m experiments.claude_w16_bounded_prepass
Written by Opus (Claude Opus 5.5) for todo.md task W16.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random
import signal
import time

import experiments.claude_v18_fast_rup as V18
import experiments.claude_v100_emit_parity as V100
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w16-bounded-prepass')


def _cands(cnf, maxlen=40):
    return [tuple(c) for c in cnf if 2 <= len(c) <= maxlen and len({abs(l) for l in c}) == len(c)]


def memo_groups(cnf):
    cs = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    cache = {}

    def excl(a, b):
        k = frozenset((a, b))
        if k not in cache:
            cache[k] = frozenset((-a, -b)) in cs or e.assumptions_conflict([a, b])
        return cache[k]
    return list(dict.fromkeys(c for c in _cands(cnf) if all(excl(a, b) for a, b in combinations(c, 2))))


def closure_engine(cnf):
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    cache = {}

    def S(a):
        if a not in cache:
            if e.conflict:
                cache[a] = 'conflict'
            else:
                v = e.value(a)
                if v is not None:
                    cache[a] = 'conflict' if v is False else frozenset()
                else:
                    start = len(e.trail)
                    e.assign(a)
                    conf = e.propagate(start)
                    implied = frozenset(e.trail[start:])
                    for l in e.trail[start:]:
                        del e.val[abs(l)]
                    del e.trail[start:]
                    cache[a] = 'conflict' if conf else implied
        return cache[a]
    return e, S


def closure_groups(cnf, fallback=False):
    cs = {frozenset(c) for c in cnf}
    e, S = closure_engine(cnf)

    def excl(a, b):
        if frozenset((-a, -b)) in cs:
            return True
        sa, sb = S(a), S(b)
        if sa == 'conflict' or sb == 'conflict' or -b in sa or -a in sb:
            return True
        return fallback and e.assumptions_conflict([a, b])
    return list(dict.fromkeys(c for c in _cands(cnf) if all(excl(a, b) for a, b in combinations(c, 2))))


def short_groups(cnf):
    cs = {frozenset(c) for c in cnf}
    e = V18.Engine([tuple(c) for c in R.physical_normalize(cnf, Counter())])
    return list(dict.fromkeys(c for c in _cands(cnf, 12)
                              if all(frozenset((-a, -b)) in cs or e.assumptions_conflict([a, b])
                                     for a, b in combinations(c, 2))))


VARIANTS = (('full', V100.prepass_groups), ('memo', memo_groups), ('closure', closure_groups),
            ('closure+', lambda cnf: closure_groups(cnf, True)), ('short', short_groups))


class Cap(Exception):
    pass


def timed(fn, cnf, cap=10.0):
    def expired(*_):
        raise Cap
    old = signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, cap)
    t0 = time.process_time()
    try:
        return fn(cnf), round(time.process_time() - t0, 3)
    except Cap:
        return None, round(time.process_time() - t0, 3)
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def decide(cnf, gs, family):
    import experiments.claude_v40_xor_reasoning as V40
    import experiments.claude_v96_parity_principle as V96
    import experiments.claude_v101_count3 as V101
    if gs is None:
        return None
    if family == 'parity':
        return bool(gs) and V40.solve([V96.equation(g) for g in gs]) is not None
    q = family
    full = gs + list(dict.fromkeys(c for c in cnf if len(c) == 1))
    saved = V101.Q
    V101.Q = q
    try:
        return V101.solve([V101.group_equation(g) for g in full]) is not None
    finally:
        V101.Q = saved


def inputs():
    import experiments.claude_v38_cdcl_vs_union as V38
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_v98_parity_heldout as V98
    import experiments.claude_v109_modq_heldout as V109
    import experiments.claude_w8b_blind_modular as W8b
    rows = [json.loads(l) for l in open('experiments/results/claude-v106-new-step-costs/run.jsonl')]
    key = {(r['source'], r['panel'], r['name']): r.get('eo_xor_cpu', 0) for r in rows}
    pool = [('v38', p, n, raw, t) for g, p, n, raw, t, *_ in V38.items()]
    pool += [('v67', f'{g}:{p}', n, raw, t) for g, p, n, raw, t in V67.items()]
    pool = [x for x in pool if (x[0], x[1], x[2]) in key]
    pool.sort(key=lambda x: -key[(x[0], x[1], x[2])])
    top, rest = pool[:150], pool[150:]
    cost = top + random.Random(16).sample(rest, min(150, len(rest)))
    out = [('cost', f'{s}:{p}:{n}', [tuple(c) for c in raw], None, key[(s, p, n)]) for s, p, n, raw, t in cost]
    out += [('decisions', f'v98:{f}_{m}', [tuple(c) for c in raw], 'parity', None)
            for f, m, raw, t in V98.instances() if not t]
    out += [('decisions', f'v109:{f}_{n}', [tuple(c) for c in raw], q, None)
            for f, q, n, raw, t in V109.instances() if not t]
    out += [('decisions', f'w8b:{n}', [tuple(c) for c in raw], int(p[1]), None)
            for g, p, n, raw, t in W8b.fresh() if not t and p.startswith('q')]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for kind, name, cnf, family, v106 in inputs():
            row = dict(kind=kind, name=name, family=family, v106_eo_xor_cpu=v106)
            ref = None
            for tag, fn in VARIANTS:
                gs, cpu = timed(fn, cnf)
                row[f'{tag}_cpu'] = cpu
                row[f'{tag}_groups'] = None if gs is None else len(gs)
                if tag == 'full':
                    ref = None if gs is None else set(gs)
                row[f'{tag}_same'] = None if gs is None or ref is None else set(gs) == ref
                if kind == 'decisions':
                    row[f'{tag}_decided'] = decide(cnf, gs, family)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for kind in ('cost', 'decisions'):
        g = [r for r in rows if r['kind'] == kind]
        for tag, _ in VARIANTS:
            cpus = sorted(r[f'{tag}_cpu'] for r in g)
            s[f'{kind}|{tag}'] = dict(
                n=len(g), capped=sum(r[f'{tag}_groups'] is None for r in g),
                same_as_full=sum(bool(r[f'{tag}_same']) for r in g),
                fewer_groups=sum(r[f'{tag}_groups'] is not None and r['full_groups'] is not None and
                                 r[f'{tag}_groups'] < r['full_groups'] for r in g),
                cpu_total=round(sum(cpus), 1), cpu_median=cpus[len(cpus) // 2], cpu_max=cpus[-1],
                over_1s=sum(c > 1 for c in cpus),
                **({'decided': sum(bool(r[f'{tag}_decided']) for r in g)} if kind == 'decisions' else {}))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
