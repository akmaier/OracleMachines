"""F58: hoist replay's cover-independent prefix out of the per-kernel loop.

F56: with F52's memo, about 35-40 % of the split's time is cover-independent
work that replay redoes per kernel. This variant of the router's replay
(built from its own source; only the pieces below are replaced, the router
file is not modified):
  * prefix: the block validation, the group-membership validation and the
    CNF scan (F48's loop) are computed once per (CNF, blocks, group ids,
    bounds) and returned without copies (Layer.demands is only read: lift
    and one assertion in measure_cnf_covered_templates);
  * table checks: the all-disabled-row and forbidden-singleton checks of
    each table read only the CNF and the blocks; their outcome (the active
    tables, or the first error) is cached with the prefix and raised at the
    same point of replay as before (after the group loop);
  * per kernel there remain: the mode and witness checks, the exclusion
    checks, terms/diagonal through F52's per-group memo, the strong/weak
    clause build and normalization.
The key is computed from the certificate's contents (block tuples, group
ids) and verified against the CNF object's identity; work counters are
replayed. Check: identical strong-kernel hashes on F46's 11 g = 7 and F55's
g = 8 refutations; group-step CPU with F52 versus F52 + F58; projected g = 9.

Run from the repository root: python3 -m experiments.claude_f58_replay_prefix
Written by Opus (Claude Opus 5.5) for todo.md task F58.
"""
from collections import Counter
from contextlib import contextmanager
import inspect
import json
from pathlib import Path
from time import process_time

import experiments.claude_cycle_repair as CR
import experiments.claude_f42_pinned_anchor as F42
import experiments.claude_f46_seven_groups as F46
import experiments.claude_f48_replay_reuse as F48
import experiments.claude_f50_seven_in_dispatcher as F50
import experiments.claude_f52_group_memo as F52
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f58-replay-prefix')
PREFIX_START = '    scopes = {}\n'
PREFIX_END = F48.END
TABLES_START = "    for i, (active, enabled) in enumerate(cert['blocks']):\n        zero, table = scopes[i], tables[i]\n"
TABLES_END = "        # Excluded ports are forbidden in the strong lane and free in the weak lane.\n"
CACHE = {}


def build_prefix():
    src = inspect.getsource(F48.ORIGINAL_REPLAY)
    a, b = src.index(PREFIX_START), src.index(PREFIX_END) + len(PREFIX_END)
    t0 = src.index(TABLES_START)
    t1 = src.index(TABLES_END)
    prefix = src[a:b]
    checks = src[t0:t1]
    # The table checks become a pass that collects (enabled) of active tables.
    checks = checks.replace('        if not active:\n            continue\n',
                            '        if not active:\n            continue\n        _active.append((i, enabled))\n')
    assert '_active.append' in checks
    fn = ('def _f58_prefix(cnf, cert, bounds, work):\n'
          + prefix
          + '    _active = []\n'
          + '    try:\n'
          + '\n'.join('    ' + l if l else l for l in checks.splitlines()) + '\n'
          + '        _table_error = None\n'
          + '    except ValueError as _e:\n'
          + '        _table_error = str(_e)\n'
          + '    return scopes, scopes_by_var, membership, demands, masks, tables, _active, _table_error\n')
    ns = {}
    exec(compile(fn, '<f58 prefix>', 'exec'), R.__dict__, ns)
    return src, ns['_f58_prefix'], prefix, checks


SRC, RAW_PREFIX, PREFIX_TEXT, CHECKS_TEXT = build_prefix()


def prefix(cnf, cert, bounds, work):
    sig = (tuple((a, tuple(e)) for a, e in cert['blocks']), tuple(tuple(ids) for ids, _ in cert['groups']), bounds)
    key = id(cnf)
    hit = CACHE.get(key)
    if hit is not None and hit[0] is cnf and hit[1] == sig:
        work['f58_prefix_reused'] += 1
        out, wdelta = hit[2], hit[3]
    else:
        w = Counter()
        try:
            out = ('ok', RAW_PREFIX(cnf, cert, bounds, w))
        except ValueError as e:
            out = ('error', str(e))
        wdelta = w
        if isinstance(cnf, tuple):
            CACHE[key] = (cnf, sig, out, wdelta)
    # Counters of the prefix itself; the table-check counter is replayed later, where replay counts it.
    for k, v in wdelta.items():
        if k != 'singleton_check_literals':
            work[k] += v
    if out[0] == 'error':
        raise ValueError(out[1])
    return (*out[1], wdelta.get('singleton_check_literals', 0))


def build_replay():
    src = SRC
    a, b = src.index(PREFIX_START), src.index(PREFIX_END) + len(PREFIX_END)
    t0 = src.index(TABLES_START)
    t1 = src.index(TABLES_END)
    new = (src[:a]
           + '    scopes, scopes_by_var, membership, demands, masks, tables, _active, _table_error, _singleton = '
             '_f58_prefix(cnf, cert, bounds, work)\n'
           + src[b:t0]
           + '    if _table_error is not None:\n'
           + '        work[\'singleton_check_literals\'] += _singleton\n'
           + '        raise ValueError(_table_error)\n'
           + '    work[\'singleton_check_literals\'] += _singleton\n'
           + '    for i, enabled in _active:\n'
           + src[t1:])
    g0 = new.index(F52.GROUP_START)
    g1 = new.index(F52.GROUP_END) + len(F52.GROUP_END)
    call_args = F52.GROUP_ARGS.replace('witnesses', 'witnesses if templates else None').replace(
        'assignments,', 'assignments if completion else None,')
    new = new[:g0] + f'        if bounds:\n            _f52_group({call_args})\n            continue\n' + new[g1:]
    new = new.replace('def replay(', 'def prefix_replay(', 1)
    new = new.replace('cycle_repair=False):', 'cycle_repair=False, _f58_prefix=None, _f52_group=None):', 1)
    ns = {}
    exec(compile(new, '<f58 prefix_replay>', 'exec'), R.__dict__, ns)
    fn = ns['prefix_replay']
    fn.__kwdefaults__['_f58_prefix'] = prefix
    fn.__kwdefaults__['_f52_group'] = F52.group_step
    return fn, new


PREFIX_REPLAY, NEW_SOURCE = build_replay()


@contextmanager
def hoisted():
    """F52's memo with replay replaced by the hoisted-prefix replay."""
    with F52.memo():
        saved = R.replay, CR.ORIGINAL['replay']
        R.replay = CR.ORIGINAL['replay'] = PREFIX_REPLAY
        CACHE.clear()
        try:
            yield
        finally:
            R.replay, CR.ORIGINAL['replay'] = saved
            CACHE.clear()


def g8_step(raw, work):
    import experiments.claude_f16_union as F16
    saved = F16.SPLIT_CAP
    F16.SPLIT_CAP = 256
    try:
        return F42.groups_step(raw, work)
    finally:
        F16.SPLIT_CAP = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    import experiments.claude_f55_eight_in_dispatcher as F55
    cases = []
    names7 = {r['name'] for r in json.loads((F46.OUT / 'run.json').read_text())['rows'] if not r['truth']}
    for x in F50.seven_group_inputs():
        if x['name'] in names7:
            cases.append(('g7', x, F52.g7_step))
    f55 = Path('experiments/results/claude-f55-eight-in-dispatcher/run.jsonl')
    names8 = {r['name'] for r in map(json.loads, f55.read_text().splitlines())
              if r['panel'] == 'eight_groups' and r['new_step'] == 'f16_split'}
    for x in F55.eight_group_inputs():
        if x['name'] in names8:
            cases.append(('g8', x, g8_step))
    rows = []
    for g, x, step in cases:
        cnf = R.physical_normalize(x['raw'], Counter())
        _, base_hashes = F52.kernel_hashes(cnf, F42.both_sides)
        with hoisted():
            _, new_hashes = F52.kernel_hashes(cnf, F42.both_sides)
        with F52.memo():
            a1, cpu1, _ = F52.timed(x['raw'], step)
        with hoisted():
            a2, cpu2, w2 = F52.timed(x['raw'], step)
        rows.append(dict(set=g, name=x['name'], kernels=len(base_hashes), hashes_identical=base_hashes == new_hashes,
                         verdicts=[a1, a2], cpu_f52=cpu1, cpu_f58=cpu2, prefix_reused=w2['f58_prefix_reused']))
        print(json.dumps(rows[-1]), flush=True)
    summary = {}
    for g in ('g7', 'g8'):
        rs = [r for r in rows if r['set'] == g]
        if not rs:
            continue
        k = sum(r['kernels'] for r in rs)
        a, b = sum(r['cpu_f52'] for r in rs), sum(r['cpu_f58'] for r in rs)
        summary[g] = dict(inputs=len(rs), kernels=k, hashes_identical=sum(r['hashes_identical'] for r in rs),
                          verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rs),
                          cpu_f52=round(a, 2), cpu_f58=round(b, 2), speedup=round(a / b, 3),
                          per_kernel_f52=round(a / k, 4), per_kernel_f58=round(b / k, 4),
                          max_cpu_f58=max(r['cpu_f58'] for r in rs))
    last = summary.get('g8') or summary['g7']
    summary['projected_g9_seconds'] = round(512 * last['per_kernel_f58'], 2)
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
