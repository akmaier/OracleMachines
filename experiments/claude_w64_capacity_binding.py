"""W64: W13's patched find_pass binds V74's original capacity.

W13 (and every route that installs it: W26's refined branch, W27, W30's
classes arm, W34's capacity step, W36, W37 / W37b, W58) builds its
find_pass by exec'ing V74's source in a COPY of V74's namespace. The copy
is taken once, outside V81.route, so the patched function's global
`capacity` is V74's original (upward search), never V81's fast_capacity,
which V81.route installs as the module attribute V74.capacity. Refined arms
therefore ran refinement plus the slow capacity search.
Fix (here, without editing W13, which frozen manifests hash): the same
patch with `capacity` looked up on V74 at call time.

Use: installed() / guarded(raw, work) / refined(raw, work) mirror W13 /
W26 with the fixed binding.
Written by Opus (Claude Opus 5.5) for todo.md task W64.
"""
import inspect

import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_w13_invariant_holes as W13
import experiments.claude_w26_refine_guard as W26


def late_capacity(local, vs, work):
    return V74.capacity(local, vs, work)


_PATCHED = []


def fixed_find_pass():
    if _PATCHED:
        return _PATCHED[0]
    src = inspect.getsource(W13.ORIGINAL_FIND_PASS)
    old = "        vs, local = sorted(comp_vars[r]), comp_clauses.get(r)\n"
    assert old in src
    src = src.replace(old, "        vs = sorted(comp_vars[r])\n"
                           "        local = _w13_canonical_local(vs, comp_clauses.get(r))\n")
    ns = dict(V74.__dict__)
    ns['_w13_canonical_local'] = W13.canonical_local
    ns['capacity'] = late_capacity
    exec(compile(src, V74.__file__, 'exec'), ns)
    _PATCHED.append(ns['find_pass'])
    return _PATCHED[0]


class installed:
    def __enter__(self):
        from experiments.claude_safe_patch import patched
        self.cm = patched(V74, 'find_pass', fixed_find_pass())
        self.cm.__enter__()

    def __exit__(self, *a):
        return self.cm.__exit__(*a)


def guarded(raw, work):
    cnf = [tuple(c) for c in raw]
    if W26.needs_refinement(cnf):
        work['w64_refined'] += 1
        with installed():
            return V81.route(raw, work)
    return V81.route(raw, work)


def refined(raw, work):
    with installed():
        return V81.route(raw, work)
