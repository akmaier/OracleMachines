"""G27-02: what the six-table and the history theorems count, read as G27-01 interface types.

Encoding: the direct CNF of a three-color palette instance. Vertex v, color c is
variable 3v+c+1; each vertex has an at-least-one clause and three at-most-one
clauses; a forbidden tuple (u,c,v,d) is the clause (-x[u,c] | -x[v,d]).

Two kinds of type on an interface X (lists of variables):
  up        the G27-01 type: the unit-propagation table of the clauses as given;
  semantic  the table of the projected relation: a conflict where no model extends
            the assignment, otherwise the X-literals every extending model sets.
The semantic type is the UP type of any piece made propagation complete on X by
lemmas (for example its prime implicates on X), G27-01 Proposition 6.

Part A, the all-depth family: a single matched edge (0,1) expanded uniformly d
times with the repository's own expand(); types on the two base terminals.
Part B, the history family: m copies of the clean block on pinned terminals with
edit A or C per copy; types per copy on the terminals and on the probed spoke, the
probe's effect, and the named and renamed counts of composite types.

Construction only: no archived record is read and nothing is solved beyond
enumerating assignments of 18-variable pieces. Writes
experiments/results/g27-02-counts/counts.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments import measure_cnf_palette_blocks as prior
from experiments import measure_cnf_palette_damage as damage
from experiments.claude_g27_01_types import UP, table, norm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'experiments/results/g27-02-counts'
ON, PROBE, OFF = (0, 0, 3, 2), (1, 2, 3, 1), (0, 1, 3, 0)


def var(v, c):
    return 3 * v + c + 1


def cnf(n, conflicts):
    out = []
    for v in range(n):
        out.append([var(v, c) for c in range(3)])
        out.extend([-var(v, a), -var(v, b)] for a, b in itertools.combinations(range(3), 2))
    out.extend([-var(u, c), -var(v, d)] for u, c, v, d in conflicts)
    return out


def semantic(n, conflicts, xs):
    """Projected-relation table on xs by enumerating colorings (exactly one color each)."""
    rel = set()
    for col in itertools.product(range(3), repeat=n):
        if all((col[u], col[v]) != (c, d) for u, c, v, d in conflicts):
            rel.add(tuple((col[(x - 1) // 3] == (x - 1) % 3) for x in xs))
    out = []
    for a in itertools.product((-1, 0, 1), repeat=len(xs)):
        ext = [r for r in rel if all(s == 0 or r[i] == (s > 0) for i, s in enumerate(a))]
        if not ext:
            out.append(None)
            continue
        out.append(tuple(x if ext[0][i] else -x for i, x in enumerate(xs)
                         if a[i] == 0 and all(r[i] == ext[0][i] for r in ext)))
    return out, rel


def terminals(*vs):
    return [var(v, c) for v in vs for c in range(3)]


def part_a(depth_max):
    n, full = 2, {(0, c, 1, c) for c in range(3)}
    xs = terminals(0, 1)
    rows, seen = [], []
    for d in range(depth_max + 1):
        f = cnf(n, full)
        t = norm(table(UP(f), xs))
        if t not in seen:
            seen.append(t)
        rel = prior.endpoint_relation(full) if n == 6 else None
        rows.append(dict(depth=d, vertices=n, constraints=len(full), clauses=len(f),
                         up_type=seen.index(t), up_conflicts=sum(v is None for v in t),
                         up_derived=sum(len(v) for v in t if v is not None),
                         terminal_relation=sorted(rel) if rel is not None else None))
        if d < depth_max:
            n, full = prior.expand(n, full)
    sem, rel = semantic(2, {(0, c, 1, c) for c in range(3)}, xs)
    return dict(rows=rows, distinct_up_types=len(seen),
                semantic=dict(relation=sorted(rel), conflicts=sum(v is None for v in sem),
                              equals_up_type=[seen.index(s) for s in seen if s == norm(sem)]),
                up_tables=seen)


def part_b(copies_max):
    gadget = set(prior.GADGET)
    pin = {(0, a, 1, b) for a, b in itertools.product(range(3), repeat=2) if (a, b) != (0, 2)}
    t_x = terminals(0, 1)
    i_x = t_x + terminals(3)
    pieces = {}
    for name, edits in (('clean', ()), ('A', (ON,)), ('C', (OFF,)), ('B', (PROBE,)),
                        ('A+B', (ON, PROBE)), ('C+B', (OFF, PROBE))):
        cons = gadget | set(edits)
        f = cnf(6, cons)
        row = {}
        for iname, xs in (('terminals', t_x), ('terminals+spoke', i_x)):
            up = norm(table(UP(f), xs))
            up_pin = norm(table(UP(f + cnf(0, pin)), xs))
            sem, _ = semantic(6, cons, xs)
            sem_pin, _ = semantic(6, cons | pin, xs)
            row[iname] = dict(up=up, up_pinned=up_pin, semantic=norm(sem), semantic_pinned=norm(sem_pin))
        row['terminal_relation'] = sorted(prior.endpoint_relation(cons))
        pieces[name] = row

    def same(a, b, iname, kind):
        return pieces[a][iname][kind] == pieces[b][iname][kind]

    pairs = {}
    for iname in ('terminals', 'terminals+spoke'):
        for kind in ('up', 'up_pinned', 'semantic', 'semantic_pinned'):
            pairs[f'{iname}/{kind}'] = dict(A_eq_C=same('A', 'C', iname, kind),
                                           A_eq_clean=same('A', 'clean', iname, kind),
                                           C_eq_clean=same('C', 'clean', iname, kind))
    # renaming between A and C at the spoke interface (semantic, pinned), allowing all signed bijections
    a_s = pieces['A']['terminals+spoke']['semantic_pinned']
    c_s = pieces['C']['terminals+spoke']['semantic_pinned']

    def invariant(t):
        # renaming invariant: per number of assigned variables, the counts of conflicts and forced literals
        out = {}
        for a, v in zip(itertools.product((-1, 0, 1), repeat=len(i_x)), t):
            k = sum(1 for s in a if s)
            c, f = out.get(k, (0, 0))
            out[k] = (c + (v is None), f + (len(v) if v is not None else 0))
        return sorted(out.items())

    # Composites: m copies sharing the pinned terminals, probe on copy i.
    comp = []
    for m in range(1, copies_max + 1):
        full = damage.composed_graph(2, [(0, 1)] * m, gadget) | pin
        n = 2 + 4 * m
        sat_unit = up_refuted = 0
        profiles = set()
        for h in range(1 << m):
            chosen = {(x, c, y + 4 * i, d) for i in range(m)
                      for x, c, y, d in [ON if h >> i & 1 else OFF]}
            base = cnf(n, full | chosen)
            prof = 0
            for i in range(m):
                x, c, y, d = PROBE
                probe = (x, c, y + 4 * i, d)
                f = base + cnf(0, {probe})
                up = UP(f).closure([])
                if up is None:
                    up_refuted += 1
                # semantic: copy i alone decides (other copies extend the common witness)
                local = gadget | pin | {ON if h >> i & 1 else OFF, PROBE}
                if not any(all((col[u], col[v]) != (cc, dd) for u, cc, v, dd in local)
                           for col in itertools.product(range(3), repeat=6)):
                    prof |= 1 << i
                else:
                    sat_unit += 1
            profiles.add(prof)
        comp.append(dict(copies=m, histories=1 << m, distinct_probe_profiles=len(profiles),
                         probes_up_refuted=up_refuted, probes_sat=sat_unit,
                         named_composite_types_lower_bound=1 << m, renamed_composite_types=m + 1))
    return dict(pieces={k: dict(terminal_relation=v['terminal_relation'],
                                **{f'{i}/{k2}': (sum(e is None for e in t), sum(len(e) for e in t if e is not None))
                                   for i in ('terminals', 'terminals+spoke') for k2, t in v[i].items()})
                        for k, v in pieces.items()},
                equalities=pairs, A_C_renaming_invariant_equal=(invariant(a_s) == invariant(c_s)),
                A_C_invariants=[invariant(a_s), invariant(c_s)],
                composites=comp)


def main():
    a = part_a(3)
    print('A', json.dumps({k: v for k, v in a.items() if k != 'up_tables'}), flush=True)
    b = part_b(4)
    print('B', json.dumps(b['equalities']), b['A_C_renaming_invariant_equal'], flush=True)
    print('B', json.dumps(b['composites']), flush=True)
    print('B', json.dumps(b['pieces']), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'counts.json').write_text(json.dumps(dict(part_a=a, part_b=b), indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
