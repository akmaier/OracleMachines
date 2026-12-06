"""Non-growing projections for signed binary twins, selector blocks and paired columns."""
from collections import defaultdict

from experiments.cnf_conflict_centers import discover_centers, replay_centers, restore_centers
from experiments.cnf_occurrence_elimination import elimination_route, physical_normalize
from experiments.cnf_probe_equivalence import substitute_block
from experiments.cnf_residual_dag import restrict
from experiments.verify_partial_plan_models import checked_model


def signed_key(positive, negative):
    """Align the two lists up to simultaneous reversal of the variable polarity."""
    a, b = tuple(sorted(positive)), tuple(sorted(negative))
    return ((a, b), 1) if a <= b else ((b, a), -1)


def binary_twins(cnf, work, *, dominance=True):
    wide = {abs(l) for c in cnf if len(c) >= 3 for l in c}
    excluded = set(wide)
    neighbors = defaultdict(list)
    work['twin_scan_literals'] += 2 * sum(map(len, cnf))
    for c in cnf:
        if len(c) == 1:
            excluded.add(abs(c[0]))
        if len(c) == 2:
            for endpoint, partner in (c, c[::-1]):
                if abs(partner) in wide:
                    neighbors[endpoint].append(partner)
                else:
                    excluded.add(abs(endpoint))
    representatives = {}
    aliases = {}
    for v in sorted({abs(l) for l in neighbors} - excluded):
        key, sign = signed_key(neighbors[v], neighbors[-v])
        work['twin_key_entries'] += len(key[0]) + len(key[1])
        rep = representatives.setdefault(key, sign * v)
        if abs(rep) != v:
            aliases[v] = sign * rep
    work['equal_twins'] += len(aliases)
    if dominance:
        # A clause on v is redundant after v is replaced by w precisely when
        # its signed tail also occurs on w. Index both orientations for lookup.
        signatures = {}
        postings = defaultdict(list)
        for rep in representatives.values():
            v = abs(rep)
            for lit in (v, -v):
                tails = frozenset((side, t) for side in (1, -1) for t in neighbors[side * lit])
                signatures[lit] = tails
                for tail in tails:
                    postings[tail].append(lit)
                work['dominance_index_entries'] += len(tails)
        proper = {}
        for rep in representatives.values():
            v = abs(rep)
            tails = signatures[v]
            anchor = min(tails, key=lambda t: (len(postings[t]), t))
            best = v
            for other in postings[anchor]:
                work['dominance_candidates'] += 1
                size = len(signatures[other])
                if size <= len(tails) or size < len(signatures[best]):
                    continue
                work['dominance_tail_check_bound'] += len(tails)
                if tails <= signatures[other] and (size > len(signatures[best]) or other < best):
                    best = other
            if best != v:
                proper[v] = best
        # The largest compatible signature is maximal by transitivity.
        # Flatten aliases of equal representatives before deleting any variable.
        for v, rep in aliases.items():
            aliases[v] = (1 if rep > 0 else -1) * proper.get(abs(rep), abs(rep))
        aliases.update(proper)
        work['dominated_representatives'] += len(proper)
    if not aliases:
        return None
    target = substitute_block(cnf, {'mapping': aliases.items()}, work)
    return physical_normalize(target, work), ('twins', aliases)


def selector_blocks(cnf, work):
    """Recognize the all-disabled row or every singleton-enabled row on a private scope."""
    scopes = defaultdict(list)
    owner = {}
    excluded = set()
    links = {}
    for c in cnf:
        work['selector_scan_literals'] += len(c)
        if len(c) >= 3:
            scope = tuple(sorted(abs(l) for l in c))
            scopes[scope].append(c)
            for v in scope:
                if owner.setdefault(v, scope) != scope:
                    excluded.add(v)
        elif len(c) == 2:
            for endpoint, target in (c, c[::-1]):
                v = abs(endpoint)
                if v in links:
                    excluded.add(v)
                links[v] = (-endpoint, target)
        elif c:
            excluded.add(abs(c[0]))

    recipes = []
    removed = set()
    projected = []
    for scope, clauses in scopes.items():
        if any(v in excluded or v not in links or abs(links[v][1]) in owner for v in scope):
            continue
        wiring = [links[v] for v in scope]
        enabled = {s for s, _ in wiring}
        # A full-scope clause is false on exactly one row. The count is the
        # number of selectors enabled on that row in the discovered orientation.
        forbidden = {sum(l not in enabled for l in c) for c in clauses}
        work['selector_row_literals'] += sum(map(len, clauses))
        active = 0 in forbidden
        if active and 1 in forbidden:
            work['singleton_declines'] += 1
            continue
        if active:
            projected.append(tuple(t for _, t in wiring))
        recipes.append((active, wiring))
        removed.update(scope)
        work['projected_blocks'] += 1
    if not recipes:
        return None
    work['selector_filter_literals'] += sum(map(len, cnf))
    kept = [c for c in cnf if not any(abs(l) in removed for l in c)]
    return physical_normalize(kept + projected, work), ('selectors', recipes)


def paired_columns(cnf, work):
    """Opposite aligned values satisfy every clause incident to either column."""
    columns = defaultdict(list)
    for i, c in enumerate(cnf):
        work['column_scan_literals'] += len(c)
        for l in c:
            columns[l].append(i)
    first = {}
    fixed = {}
    for v in sorted({abs(l) for l in columns}):
        key, sign = signed_key(columns[v], columns[-v])
        work['column_key_entries'] += len(key[0]) + len(key[1])
        rep = first.setdefault(key, sign * v)
        if abs(rep) != v and abs(rep) not in fixed:
            fixed[abs(rep)] = rep > 0
            fixed[v] = sign < 0
    if not fixed:
        return None
    return physical_normalize(restrict(cnf, fixed, work), work), ('columns', fixed)


def replay_step(cnf, step, work):
    """Derive the target from the claimed lift and the source, without searching."""
    kind, recipe = step
    kept = []
    work['replay_source_literals'] += sum(map(len, cnf))
    if kind == 'centers':
        return replay_centers(cnf, recipe, work)
    if kind == 'twins':
        if any(type(v) is not int or v <= 0 or type(t) is not int or not t or abs(t) in recipe
               for v, t in recipe.items()):
            raise ValueError('Deleted or invalid twin representative')
        retained = {frozenset(c) for c in cnf if all(abs(l) not in recipe for l in c)}
        seen = set()
        for c in cnf:
            removed = {abs(l) for l in c if abs(l) in recipe}
            if removed:
                seen.update(removed)
                mapped = frozenset((1 if l > 0 else -1) * recipe.get(abs(l), abs(l)) for l in c)
                if mapped not in retained:
                    raise ValueError('A removed twin clause has no retained counterpart')
        if seen != recipe.keys():
            raise ValueError('Absent twin variable')
        kept = retained
    elif kind == 'columns':
        if any(type(v) is not int or v <= 0 or type(value) is not bool for v, value in recipe.items()):
            raise ValueError('Invalid paired assignment')
        for c in cnf:
            if all(abs(l) not in recipe for l in c):
                kept.append(c)
            elif not any(abs(l) in recipe and recipe[abs(l)] == (l > 0) for l in c):
                raise ValueError('A touching clause is unsatisfied by the paired assignment')
    elif kind == 'selectors':
        owner = {}
        expected_links = set()
        zero_rows = []
        forbidden = [set() for _ in recipe]
        for i, (active, wiring) in enumerate(recipe):
            if type(active) is not bool:
                raise ValueError('Invalid selector row flag')
            zero = frozenset(s for s, _ in wiring)
            if len(zero) < 3 or len(zero) != len(wiring):
                raise ValueError('Invalid selector block size')
            zero_rows.append(zero)
            for s, t in wiring:
                if type(s) is not int or type(t) is not int or not s or not t or abs(s) in owner:
                    raise ValueError('Overlapping or invalid selector variables')
                owner[abs(s)] = i
                expected_links.add(frozenset((-s, t)))
            if active:
                kept.append(tuple(t for _, t in wiring))
        if any(abs(t) in owner for _, wiring in recipe for _, t in wiring):
            raise ValueError('Deleted selector target')
        for c in cnf:
            blocks = {owner[abs(l)] for l in c if abs(l) in owner}
            if not blocks:
                kept.append(c)
            elif len(c) == 2 and frozenset(c) in expected_links:
                expected_links.remove(frozenset(c))
            elif len(blocks) == 1:
                i = next(iter(blocks))
                if len(c) != len(zero_rows[i]) or any(owner.get(abs(l)) != i for l in c):
                    raise ValueError('Nonlocal or partial selector clause')
                forbidden[i].add(frozenset(c))
            else:
                raise ValueError('Coupled selector blocks')
        if expected_links:
            raise ValueError('Missing selector implication')
        for (active, _), zero, table in zip(recipe, zero_rows, forbidden):
            if (zero in table) != active:
                raise ValueError('Invalid all-disabled selector row')
            if active:
                work['replay_singleton_literals'] += len(zero)**2
                if any(((zero - {s}) | {-s}) in table for s in zero):
                    raise ValueError('Forbidden singleton selector row')
    else:
        raise ValueError('Unknown projection step')
    return physical_normalize(kept, work)


def project_kernel(cnf, work, *, dominance=True, conflicts=False):
    steps = []
    passes = [(binary_twins, {'dominance': dominance})]
    if conflicts:
        passes.append((discover_centers, {}))
    passes.extend(((selector_blocks, {}), (paired_columns, {})))
    while cnf and cnf != ((),):
        start = len(steps)
        for project, options in passes:
            result = project(cnf, work, **options)
            if result is None:
                continue
            target, step = result
            if replay_step(cnf, step, work) != target:
                raise ValueError('Projection target differs from independently replayed clauses')
            cnf = target
            steps.append(step)
            kind, recipe = step
            entries = sum(len(wiring) for _, wiring in recipe) if kind == 'selectors' else len(recipe)
            if kind == 'centers':
                entries = sum(len(ids) + len(left) + len(right) + 2 * len(links)
                              for ids, left, right, links in recipe)
            work[kind + '_applications'] += 1
            work['saved_entries'] += entries
        if len(steps) == start:
            break
        work['projection_rounds'] += 1
    return cnf, steps


def lift_model(raw, model, steps, work):
    lifted = dict(model)

    def true(lit):
        return lifted.get(abs(lit), False) == (lit > 0)

    for kind, recipe in reversed(steps):
        if kind == 'centers':
            restore_centers(lifted, recipe, work)
        elif kind == 'twins':
            lifted.update((v, true(rep)) for v, rep in recipe.items())
            work['lift_entries'] += len(recipe)
        elif kind == 'columns':
            lifted.update(recipe)
            work['lift_entries'] += len(recipe)
        else:
            for active, wiring in recipe:
                chosen = next((s for s, t in wiring if true(t)), None) if active else None
                if active and chosen is None:
                    raise ValueError('Projected clause has no enabling target')
                for s, _ in wiring:
                    lifted[abs(s)] = (s == chosen) == (s > 0)
                work['lift_entries'] += len(wiring)
    return checked_model(raw, lifted, work)


def selector_route(raw, work, *, fallback=True, dominance=True, conflicts=False):
    """Route the checked kernel; enable conflicts to also try complete bipartite components."""
    raw = tuple(map(tuple, raw))
    kernel, steps = project_kernel(physical_normalize(raw, work), work, dominance=dominance, conflicts=conflicts)
    work['selector_kernel_clauses'] += len(kernel)
    answer, model = elimination_route(kernel if steps else raw, work)
    if answer is not None:
        return answer, lift_model(raw, model, steps, work) if steps and answer else model
    if steps and fallback:
        work['original_fallbacks'] += 1
        if any(kind == 'centers' for kind, _ in steps):
            return selector_route(raw, work, dominance=dominance)
        return elimination_route(raw, work)
    return None, None
