"""F47: reuse discovery's cover-independent scan across the split's joint covers.

F37: per joint cover the split spends 47 % in discover and 49 % in replay over
the whole CNF; only the forced template choice differs between covers. In
cnf_two_center_router.discover, everything before the per-group
bounds_from_demands call -- the scope/owner scan, the port and orientation
scan, the block classification and the connected port groups -- reads only
the CNF, never the forced ports. cached_discover is discover with that scan
memoized per CNF object (same object, same options), followed by the
unchanged per-group bounds_from_demands calls (looked up on the router module
at call time, so the repair patch still applies). The router file is not
modified.
Check on F29's 12 g = 6 split refutations (768 joint covers):
  * every strong-kernel hash identical with and without the cache (F17's
    strong_kernel);
  * group-step CPU with and without the cache, verdicts identical;
  * projected g = 7 cost (F46: 128 kernels, 14.2-14.7 s).

Run from the repository root: python3 -m experiments.claude_f47_discovery_reuse
Written by Opus (Claude Opus 5.5) for todo.md task F47.
"""
from collections import Counter, defaultdict
from contextlib import contextmanager
from itertools import product
import json
from pathlib import Path
from time import process_time

import experiments.claude_cycle_repair as CR
import experiments.claude_f17_split_certificates as C17
import experiments.claude_f22_union as F22
import experiments.claude_f29_union as F29
import experiments.cnf_two_center_router as R
from experiments.claude_a4_cover_choice import minimal_covers
from experiments.claude_f21_template_ties import tie_break

OUT = Path('experiments/results/claude-f47-discovery-reuse')
ORIGINAL_DISCOVER = R.discover
CACHE = {}


def scan(cnf, work):
    """The cover-independent part of discover; returns None where discover would."""
    scopes = defaultdict(list)
    owner = {}
    work['layer_scan_literals'] += sum(map(len, cnf))
    for c in cnf:
        if len(c) < 2:
            return None
        if len(c) > 2:
            scope = tuple(sorted(abs(l) for l in c))
            for v in scope:
                if owner.setdefault(v, scope) != scope:
                    return None
            scopes[scope].append(c)
    if not scopes:
        return None
    ports = defaultdict(list)
    orientation = {}
    for c in cnf:
        if len(c) != 2:
            continue
        a, t = c
        if abs(a) not in owner:
            a, t = t, a
        if abs(a) not in owner or abs(t) in owner or orientation.setdefault(abs(a), -a) != -a:
            return None
        ports[t].append(-a)
    if orientation.keys() != owner.keys():
        return None
    blocks = []
    for scope, rows in scopes.items():
        enabled = [orientation[v] for v in scope]
        enabled_set = set(enabled)
        forbidden = {sum(l not in enabled_set for l in row) for row in rows}
        if 0 in forbidden and 1 in forbidden:
            return None
        blocks.append((0 in forbidden, enabled))
    incident = defaultdict(set)
    for t, enablers in ports.items():
        for s in enablers:
            incident[s].add(abs(t))
    components = []
    visited = set()
    for root in sorted({abs(t) for t in ports}):
        if root in visited:
            continue
        stack = [root]
        visited.add(root)
        ids = []
        while stack:
            v = stack.pop()
            ids.append(v)
            for s in (*ports[v], *ports[-v]):
                for neighbor in incident.pop(s, ()):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        stack.append(neighbor)
        components.append(ids)
    return dict(ports=ports, blocks=blocks, components=components)


def cached_discover(cnf, work, *, bounds=False, repair=False, templates=False, covered=False, completion=False,
                    cycle_repair=False):
    completion = completion or cycle_repair
    templates = templates or covered or completion
    bounds = bounds or repair or templates
    if not bounds:
        return ORIGINAL_DISCOVER(cnf, work, bounds=bounds, repair=repair, templates=templates, covered=covered,
                                 completion=completion, cycle_repair=cycle_repair)
    hit = CACHE.get(id(cnf))
    if hit is not None and hit[0] is cnf:
        pre = hit[1]
        work['discover_scan_reused'] += 1
    else:
        pre = scan(cnf, work)
        if isinstance(cnf, tuple):
            CACHE[id(cnf)] = (cnf, pre)
    if pre is None:
        return None
    excluded = [] if repair or templates else None
    witnesses = [] if templates else None
    completions = [] if completion else None
    repairs = [] if cycle_repair else None
    groups = []
    for ids in pre['components']:
        rectangles = R.bounds_from_demands(ids, pre['ports'], work, excluded=excluded, templates=witnesses,
                                           covered=covered, completions=completions, repairs=repairs)
        if rectangles is None:
            work['cover_declines'] += 1
            return None
        groups.append((sorted(ids), rectangles))
    cert = {'groups': groups, 'blocks': [(a, list(e)) for a, e in pre['blocks']]}
    if repair or templates:
        cert['mode'] = 'complementary_bounds' if templates else 'one_type_repair'
        cert['excluded_ports'] = sorted(excluded)
        if templates:
            cert['template_ports'] = witnesses
            if covered:
                cert['mode'] = 'covered_templates'
            if completion:
                cert['mode'] = 'completed_templates'
                cert['completed_assignments'] = completions
            if cycle_repair:
                cert['mode'] = 'repaired_templates'
                cert['cycle_repairs'] = repairs
    else:
        cert['mode'] = 'one_bit_bounds'
    return cert


@contextmanager
def reuse():
    saved_r, saved_c = R.discover, CR.ORIGINAL['discover']
    R.discover = CR.ORIGINAL['discover'] = cached_discover
    CACHE.clear()
    try:
        yield
    finally:
        R.discover, CR.ORIGINAL['discover'] = saved_r, saved_c
        CACHE.clear()


def kernel_hashes(cnf):
    with tie_break():
        _, sts = C17.recover(cnf)
        covs = [[sorted(p for t in X for p in st['classes'][t]) for X in [set(c) for c in minimal_covers(st['adj'])]]
                for st in sts]
        return [C17.khash(C17.strong_kernel(cnf, [p for gi, ci in enumerate(combo) for p in covs[gi][ci]]))
                for combo in product(*[range(len(c)) for c in covs])]


def timed_step(raw):
    t0 = process_time()
    w = Counter()
    answer, _ = F22.groups_step(raw, w)
    return answer, round(process_time() - t0, 3), w


def main():
    OUT.mkdir(parents=True, exist_ok=True)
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
        base_hashes = kernel_hashes(cnf)
        with reuse():
            reuse_hashes = kernel_hashes(cnf)
        a0, cpu0, _ = timed_step(x['raw'])
        with reuse():
            a1, cpu1, w1 = timed_step(x['raw'])
        rows.append(dict(name=x['name'], kernels=len(base_hashes), hashes_identical=base_hashes == reuse_hashes,
                         verdict_base=a0, verdict_reuse=a1, cpu_base=cpu0, cpu_reuse=cpu1,
                         scan_reused=w1['discover_scan_reused']))
        print(json.dumps(rows[-1]), flush=True)
    base, new = sum(r['cpu_base'] for r in rows), sum(r['cpu_reuse'] for r in rows)
    kernels = sum(r['kernels'] for r in rows)
    summary = dict(inputs=len(rows), kernels=kernels, hashes_identical=sum(r['hashes_identical'] for r in rows),
                   verdicts_identical=sum(r['verdict_base'] == r['verdict_reuse'] for r in rows),
                   cpu_base=round(base, 2), cpu_reuse=round(new, 2), speedup=round(base / new, 3),
                   per_kernel_base=round(base / kernels, 4), per_kernel_reuse=round(new / kernels, 4),
                   projected_g7_seconds=round(14.74 * new / base, 2))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
