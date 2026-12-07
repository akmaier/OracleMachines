"""F48: reuse replay's certificate-independent CNF scan across the split's joint covers.

cnf_two_center_router.replay scans the whole CNF into demands, masks and table
rows (the loop from `demands = defaultdict(list)` to the 'Absent private bit
or selector link' check). That loop reads only the CNF, the certificate's
blocks and the group ids -- identical across the joint covers of one split --
never the rectangles, templates, completions, repairs or exclusions. Here the
router's own replay source is taken verbatim and only that loop is replaced by
a memoized call keyed by (CNF object, blocks, group ids); a ValueError raised
by the scan is cached and re-raised, so the checker rejects exactly what it
rejected before. All other names resolve in the router's module namespace at
call time (so the repair patch still applies). The router file is not modified.
Check on F29's 12 g = 6 split refutations (768 joint covers), with F47's
discovery reuse:
  * every strong-kernel hash identical to the unmodified router;
  * group-step CPU: baseline, F47 only, F47 + F48; verdicts identical;
  * projected g = 7 cost (F46's slowest refutation, 14.74 s).

Run from the repository root: python3 -m experiments.claude_f48_replay_reuse
Written by Opus (Claude Opus 5.5) for todo.md task F48.
"""
from collections import Counter
from contextlib import contextmanager
import inspect
import json
from pathlib import Path

import experiments.claude_cycle_repair as CR
import experiments.claude_f29_union as F29
import experiments.claude_f47_discovery_reuse as F47
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/claude-f48-replay-reuse')
ORIGINAL_REPLAY = R.replay
CACHE = {}
START = '    demands = defaultdict(list)\n'
END = "        raise ValueError('Absent private bit or selector link')\n"


def scan(cnf, cert, scopes, scopes_by_var, membership, n_tables, work):
    key = id(cnf)
    sig = (tuple((a, tuple(e)) for a, e in cert['blocks']), tuple(tuple(ids) for ids, _ in cert['groups']))
    hit = CACHE.get(key)
    if hit is not None and hit[0] is cnf and hit[1] == sig:
        work['replay_scan_reused'] += 1
        out = hit[2]
    else:
        out = _scan(cnf, cert, scopes, scopes_by_var, membership, n_tables, work)
        if isinstance(cnf, tuple):
            CACHE[key] = (cnf, sig, out)
    if out[0] == 'error':
        raise ValueError(out[1])
    _, demands, masks, tables = out
    return {s: list(v) for s, v in demands.items()}, masks, tables


def _scan(cnf, cert, scopes, scopes_by_var, membership, n_tables, work):
    from collections import defaultdict
    demands = defaultdict(list)
    masks = [dict() for _ in cert['groups']]
    tables = [set() for _ in range(n_tables)]
    group_of = {}
    seen = set()
    work['replay_input_literals'] += sum(map(len, cnf))
    for c in cnf:
        if len(c) == 2:
            a, t = c
            if abs(a) not in scopes_by_var:
                a, t = t, a
            if abs(a) not in scopes_by_var or abs(t) not in membership:
                return ('error', 'Unrecorded link endpoint')
            s = -a
            group, j = membership[abs(t)]
            if s not in scopes[scopes_by_var[abs(s)]] or group_of.setdefault(s, group) != group:
                return ('error', 'Inconsistent enabling literal or group')
            demands[s].append(t)
            masks[group].setdefault(s, [0, 0])[int(t < 0)] |= 1 << j
            seen.add(abs(t))
        else:
            if not c or abs(c[0]) not in scopes_by_var:
                return ('error', 'Unrecorded clause')
            i = scopes_by_var[abs(c[0])]
            if len(c) != len(scopes[i]) or any(scopes_by_var.get(abs(l)) != i for l in c):
                return ('error', 'Partial or coupled table')
            tables[i].add(frozenset(c))
    if seen != membership.keys() or len(demands) != len(scopes_by_var):
        return ('error', 'Absent private bit or selector link')
    return ('ok', demands, masks, tables)


def build_cached_replay():
    src = inspect.getsource(ORIGINAL_REPLAY)
    a = src.index(START)
    b = src.index(END) + len(END)
    call = ('    demands, masks, tables = _f48_scan(cnf, cert, scopes, scopes_by_var, membership, len(tables), work)\n')
    new = src[:a] + call + src[b:]
    new = new.replace('def replay(', 'def cached_replay(', 1)
    assert new.count('cycle_repair=False):') >= 1
    new = new.replace('cycle_repair=False):', 'cycle_repair=False, _f48_scan=None):', 1)
    ns = {}
    exec(compile(new, '<f48 cached_replay>', 'exec'), R.__dict__, ns)
    fn = ns['cached_replay']
    fn.__kwdefaults__['_f48_scan'] = scan
    return fn, src[a:b]


CACHED_REPLAY, REPLACED = build_cached_replay()


@contextmanager
def reuse():
    saved_r, saved_c = R.replay, CR.ORIGINAL['replay']
    R.replay = CR.ORIGINAL['replay'] = CACHED_REPLAY
    CACHE.clear()
    try:
        yield
    finally:
        R.replay, CR.ORIGINAL['replay'] = saved_r, saved_c
        CACHE.clear()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert REPLACED.count('\n') >= 20     # the whole scan loop, not a fragment
    names = set()
    for line in (F29.OUT / 'run.jsonl').read_text().splitlines():
        if line.startswith('{"panel"'):
            r = json.loads(line)
            if r['panel'] == 'six_groups' and r['new'] and r['new_step'] == 'f16_split':
                names.add(r['name'])
    assert len(names) == 12
    rows = []
    for x in F29.inputs():
        if x['panel'] != 'six_groups' or x['name'] not in names:
            continue
        cnf = R.physical_normalize(x['raw'], Counter())
        base_hashes = F47.kernel_hashes(cnf)
        with F47.reuse(), reuse():
            both_hashes = F47.kernel_hashes(cnf)
        a0, cpu0, _ = F47.timed_step(x['raw'])
        with F47.reuse():
            a1, cpu1, _ = F47.timed_step(x['raw'])
        with F47.reuse(), reuse():
            a2, cpu2, w2 = F47.timed_step(x['raw'])
        rows.append(dict(name=x['name'], kernels=len(base_hashes), hashes_identical=base_hashes == both_hashes,
                         verdicts=[a0, a1, a2], cpu_base=cpu0, cpu_f47=cpu1, cpu_f47_f48=cpu2,
                         replay_scan_reused=w2['replay_scan_reused']))
        print(json.dumps(rows[-1]), flush=True)
    base = sum(r['cpu_base'] for r in rows)
    f47 = sum(r['cpu_f47'] for r in rows)
    both = sum(r['cpu_f47_f48'] for r in rows)
    kernels = sum(r['kernels'] for r in rows)
    summary = dict(inputs=len(rows), kernels=kernels, hashes_identical=sum(r['hashes_identical'] for r in rows),
                   verdicts_identical=sum(len(set(r['verdicts'])) == 1 for r in rows),
                   cpu_base=round(base, 2), cpu_f47=round(f47, 2), cpu_f47_f48=round(both, 2),
                   speedup_f47=round(base / f47, 3), speedup_f47_f48=round(base / both, 3),
                   per_kernel_f47_f48=round(both / kernels, 4),
                   projected_g7_seconds=round(14.74 * both / base, 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
