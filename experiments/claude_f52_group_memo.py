"""F52: per-group memoization in the split, on top of F47 + F48.

Precondition (checked, not assumed): discover calls bounds_from_demands once
per connected port component; a forced port can influence that call only
through forced_complete, which reads FORCE['ports'] intersected with the
members of the component's own classes. Checked per joint cover: the
components partition the ports, every forced port lies in exactly one
component, and the components are exactly the captured groups.
Memo 1 (discover): bounds_from_demands (claude_cycle_repair.ORIGINAL's entry,
so capturing_bounds still records the group ids) memoized per
(ports object, component ids, forced ports in the component, completion
rule, MINIMIZE flag, options). Its side effects -- appends to the excluded /
template / completion / repair lists, to claude_repair_compose.REPAIRS, and
the work counters -- are recorded and replayed on a hit; the same result
objects are returned.
Memo 2 (replay): the per-group block of replay's bounds branch (template,
completion and repair checks, exclusion agreement, checked_bounds) is taken
verbatim from the router's source into a function and memoized per
(local masks object, group index, ids, rectangles object, template port,
completion object, repair record object, excluded ports in the group,
options); identity of every keyed object is re-checked on a hit. Its outputs
(diagonal entries, terms, retained ports, work deltas, or the ValueError) are
replayed. The router file is not modified.
Check: identical strong-kernel hashes against the unmodified router on F29's
12 g = 6 refutations (F21's rule, as F48) and F46's g = 7 refutations (F42's
rule); identical verdicts; group-step CPU for F47 + F48 versus
F47 + F48 + F52; projected g = 8 cost.

Run from the repository root: python3 -m experiments.claude_f52_group_memo
Written by Opus (Claude Opus 5.5) for todo.md task F52.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
import inspect
from itertools import product
import json
from pathlib import Path
import textwrap
from time import process_time

import experiments.claude_cycle_repair as CR
import experiments.claude_f16_union as F16
import experiments.claude_f22_union as F22
import experiments.claude_f17_split_certificates as C17
import experiments.claude_f29_union as F29
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f47_discovery_reuse as F47
import experiments.claude_f48_replay_reuse as F48
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_repair_compose as X
import experiments.cnf_two_center_router as R
from experiments.claude_a1_repair_verdict import FORCE
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f21_template_ties import tie_break

OUT = Path('experiments/results/claude-f52-group-memo')
ORIGINAL_BOUNDS = CR.ORIGINAL['bounds_from_demands']
BOUNDS_CACHE, GROUP_CACHE, PORTS_OF = {}, {}, {}
CHECK = {'on': False, 'violations': 0, 'covers_checked': 0}


def component_ports(ports, ids):
    key = (id(ports), tuple(ids))
    hit = PORTS_OF.get(key)
    if hit is None or hit[0] is not ports:
        hit = (ports, frozenset(s for v in ids for s in (*ports.get(v, ()), *ports.get(-v, ()))))
        PORTS_OF[key] = hit
    return hit[1]


def cached_bounds(ids, ports, work, *, excluded=None, templates=None, covered=False, completions=None,
                  repairs=None):
    mine = component_ports(ports, ids)
    forced = frozenset(FORCE.get('ports') or ()) & mine
    rule = (R.complete_template, R.preferred_template, R.misses_both)
    key = (id(ports), tuple(ids), forced, *map(id, rule), X.MINIMIZE['on'], covered,
           excluded is None, templates is None, completions is None, repairs is None)
    lists = [excluded, templates, completions, repairs, X.REPAIRS]
    hit = BOUNDS_CACHE.get(key)
    if hit is not None and hit[0] is ports and all(a is b for a, b in zip(hit[1], rule)):
        _, _, result, deltas, wdelta = hit
        for target, delta in zip(lists, deltas):
            if target is not None:
                target.extend(delta)
        work.update(wdelta)
        work['f52_bounds_reused'] += 1
        return result
    before = [len(t) if t is not None else 0 for t in lists]
    w0 = Counter(work)
    result = ORIGINAL_BOUNDS(ids, ports, work, excluded=excluded, templates=templates, covered=covered,
                             completions=completions, repairs=repairs)
    deltas = [list(t[b:]) if t is not None else [] for t, b in zip(lists, before)]
    wdelta = Counter({k: v - w0.get(k, 0) for k, v in work.items() if v != w0.get(k, 0)})
    BOUNDS_CACHE[key] = (ports, rule, result, deltas, wdelta)
    return result


GROUP_START = '        if bounds:\n            available = local\n'
GROUP_END = '            retained.update(inner)\n            continue\n'
GROUP_ARGS = ('index, ids, rectangles, local, witnesses, assignments, cert, bounds, repair, templates, covered, '
              'completion, cycle_repair, excluded, work, diagonal, terms, retained')


def build():
    src = inspect.getsource(F48.ORIGINAL_REPLAY)
    a = src.index(GROUP_START)
    b = src.index(GROUP_END) + len(GROUP_END)
    block = src[a + len('        if bounds:\n'):b - len('            continue\n')]
    body = textwrap.dedent(block)
    helper = f'def _f52_group_body({GROUP_ARGS}):\n' + textwrap.indent(body, '    ')
    ns = {}
    exec(compile(helper, '<f52 group body>', 'exec'), R.__dict__, ns)
    # The replay used in the split: F48's scan reuse plus this group memo.
    new = src[:a] + ('        if bounds:\n'
                     f'            _f52_group({GROUP_ARGS.replace("witnesses", "witnesses if templates else None").replace("assignments,", "assignments if completion else None,")})\n'
                     '            continue\n') + src[b:]
    s0 = new.index(F48.START)
    s1 = new.index(F48.END) + len(F48.END)
    new = new[:s0] + ('    demands, masks, tables = _f48_scan(cnf, cert, scopes, scopes_by_var, membership, len(tables), '
                      'work)\n') + new[s1:]
    new = new.replace('def replay(', 'def group_replay(', 1)
    new = new.replace('cycle_repair=False):', 'cycle_repair=False, _f48_scan=None, _f52_group=None):', 1)
    ns2 = {}
    exec(compile(new, '<f52 group_replay>', 'exec'), R.__dict__, ns2)
    fn = ns2['group_replay']
    fn.__kwdefaults__['_f48_scan'] = F48.scan
    fn.__kwdefaults__['_f52_group'] = group_step
    return ns['_f52_group_body'], fn, block


def group_step(index, ids, rectangles, local, witnesses, assignments, cert, bounds, repair, templates, covered,
               completion, cycle_repair, excluded, work, diagonal, terms, retained):
    port = witnesses[index] if witnesses is not None else None
    assignment = assignments[index] if assignments is not None else None
    record = cert['repairs'][index] if 'repairs' in cert and index < len(cert['repairs']) else None
    cyc = cert['cycle_repairs'][index] if cycle_repair else None
    objs = (local, rectangles, assignment, record, cyc)
    key = (index, tuple(ids), *map(id, objs), port, frozenset(local.keys() & excluded),
           bounds, repair, templates, covered, completion, cycle_repair,
           id(R.check_completion), id(R.misses_both), id(R.check_repaired_completion), id(R.checked_bounds))
    hit = GROUP_CACHE.get(key)
    if hit is not None and all(x is y for x, y in zip(hit[0], objs)):
        out = hit[1]
        work['f52_groups_reused'] += 1
    else:
        d, t, r = {}, defaultdict(list), set()
        w0 = Counter(work)
        try:
            GROUP_BODY(index, ids, rectangles, local, witnesses, assignments, cert, bounds, repair, templates,
                       covered, completion, cycle_repair, excluded, work, d, t, r)
            err = None
        except ValueError as e:
            err = str(e)
        wdelta = Counter({k: v - w0.get(k, 0) for k, v in work.items() if v != w0.get(k, 0)})
        out = (d, dict(t), r, wdelta, err)
        GROUP_CACHE[key] = (objs, out)
        work.subtract(wdelta)             # applied once below, identically for a miss and a hit
    d, t, r, wdelta, err = out
    work.update(wdelta)
    if err is not None:
        raise ValueError(err)
    diagonal.update(d)
    for s, v in t.items():
        terms[s].extend(v)
    retained.update(r)


GROUP_BODY, GROUP_REPLAY, REPLACED = build()


def checked_discover(cnf, work, **options):
    """F47's cached_discover; with CHECK on, also verifies the per-component precondition."""
    cert = F47.cached_discover(cnf, work, **options)
    if CHECK['on'] and cert is not None and FORCE.get('ports'):
        pre = F47.CACHE[id(cnf)][1]
        owners = Counter()
        for ids in pre['components']:
            for s in component_ports(pre['ports'], ids):
                owners[s] += 1
        forced = set(FORCE['ports'])
        CHECK['covers_checked'] += 1
        if any(n != 1 for n in owners.values()) or not forced <= owners.keys():
            CHECK['violations'] += 1
    return cert


@contextmanager
def memo():
    saved = (R.discover, CR.ORIGINAL['discover'], R.replay, CR.ORIGINAL['replay'], R.bounds_from_demands,
             CR.ORIGINAL['bounds_from_demands'])
    R.discover = CR.ORIGINAL['discover'] = checked_discover
    R.replay = CR.ORIGINAL['replay'] = GROUP_REPLAY
    CR.ORIGINAL['bounds_from_demands'] = cached_bounds
    for c in (F47.CACHE, F48.CACHE, BOUNDS_CACHE, GROUP_CACHE, PORTS_OF):
        c.clear()
    try:
        yield
    finally:
        (R.discover, CR.ORIGINAL['discover'], R.replay, CR.ORIGINAL['replay'], R.bounds_from_demands,
         CR.ORIGINAL['bounds_from_demands']) = saved
        for c in (F47.CACHE, F48.CACHE, BOUNDS_CACHE, GROUP_CACHE, PORTS_OF):
            c.clear()


def kernel_hashes(cnf, rule):
    with rule():
        _, sts = C17.recover(cnf)
        covs = [[sorted(p for t in X_ for p in st['classes'][t]) for X_ in [set(c) for c in minimal_covers(st['adj'])]]
                for st in sts]
        return len(sts), [C17.khash(C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]]))
                          for combo in product(*[range(len(c)) for c in covs])]


def timed(raw, step):
    t0 = process_time()
    w = Counter()
    answer, _ = step(raw, w)
    return answer, round(process_time() - t0, 3), w


def g7_step(raw, work):
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = 128
    try:
        return F42.groups_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert REPLACED.count('\n') >= 30
    cases = []
    names6 = set()
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['panel'] == 'six_groups' and r['new'] and r['new_step'] == 'f16_split':
                names6.add(r['name'])
    assert len(names6) == 12
    for x in F29.inputs():
        if x['panel'] == 'six_groups' and x['name'] in names6:
            cases.append(('g6', x, tie_break, F22.groups_step))
    names7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    for x in F50.seven_group_inputs():
        if x['name'] in names7:
            cases.append(('g7', x, F42.both_sides, g7_step))
    rows = []
    for g, x, rule, step in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        groups, base_hashes = kernel_hashes(cnf, rule)
        CHECK['on'] = True
        with memo():
            groups2, memo_hashes = kernel_hashes(cnf, rule)
        CHECK['on'] = False
        with F47.reuse(), F48.reuse():
            a1, cpu1, _ = timed(x['raw'], step)
        with memo():
            a2, cpu2, w2 = timed(x['raw'], step)
        rows.append(dict(set=g, name=x['name'], groups=groups, captured_groups_match=groups == groups2,
                         kernels=len(base_hashes), hashes_identical=base_hashes == memo_hashes,
                         verdicts=[a1, a2], cpu_f47_f48=cpu1, cpu_f52=cpu2,
                         bounds_reused=w2['f52_bounds_reused'], groups_reused=w2['f52_groups_reused']))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g6', 'g7'):
        rs = [r for r in rows if r['set'] == g]
        k = sum(r['kernels'] for r in rs)
        a, b = sum(r['cpu_f47_f48'] for r in rs), sum(r['cpu_f52'] for r in rs)
        summary[g] = dict(inputs=len(rs), kernels=k, hashes_identical=sum(r['hashes_identical'] for r in rs),
                          verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rs),
                          cpu_f47_f48=round(a, 2), cpu_f52=round(b, 2), speedup=round(a / b, 3),
                          per_kernel_f47_f48=round(a / k, 4), per_kernel_f52=round(b / k, 4),
                          max_cpu_f52=max(r['cpu_f52'] for r in rs))
    summary['precondition'] = dict(covers_checked=CHECK['covers_checked'], violations=CHECK['violations'])
    summary['projected_g8_seconds'] = round(256 * summary['g7']['per_kernel_f52'], 2)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
