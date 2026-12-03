"""Checked direct CNF encoding of three-color NAE scopes, with signed variable names."""
from dataclasses import dataclass

from . import cnf_palette_boundary as boundary

indexed = boundary.indexed


@dataclass(frozen=True)
class SignedNAE:
    clauses: tuple
    choices: tuple
    address: dict
    table: boundary.FactorTable
    words: int

    def answer(self, units, meter, *, witness=False):
        """Apply signed unit assumptions and optionally lift and check a Boolean model."""
        with indexed.workspace(meter):
            meter.reserve(8*self.table.width + len(units) + 10)
            meter.visit('bind_signed_nae_assumptions', 4*self.table.width + 9*len(units))
            domains = [7]*self.table.width
            for lit in units:
                if type(lit) is not int or abs(lit) not in self.address:
                    raise ValueError('unknown signed boundary literal')
                vertex, color, name = self.address[abs(lit)]
                domains[vertex] &= (1 << color) if lit == name else (7 ^ (1 << color))
            def possible():
                meter.visit('check_nae_domains', 5*len(domains))
                if 0 in domains:
                    return False
                if all(mask.bit_count() == 1 for mask in domains):
                    return self.table.point(tuple(mask.bit_length()-1 for mask in domains), meter)
                return self.table.with_relations(domains, (), meter)
            ok = possible()
            if not ok or not witness:
                return ok, None
            for v, mask in enumerate(domains):
                if mask.bit_count() > 1:
                    for c in indexed.DIGITS:
                        domains[v] = 1 << c
                        if mask & domains[v] and possible():
                            break
                    else:
                        raise AssertionError('no lift for a positive NAE response')
            meter.reserve(16*len(domains)+8)
            meter.visit('lift_signed_nae_model', 12*len(domains) + len(units))
            model = frozenset(lit if domains[v] == 1<<c else -lit for v,row in enumerate(self.choices)
                              for c,lit in enumerate(row))
            for row in self.clauses:
                meter.visit('check_raw_nae_clause', 2+3*len(row))
                if not any(lit in model for lit in row):
                    raise AssertionError('lift violates the source')
            if not all(lit in model for lit in units):
                raise AssertionError('lift violates a signed assumption')
            return True, model


def _decode(raw, meter, *, streamed=False):
    if streamed:
        meter.visit('size_streamed_nae_decoder', 3*len(raw))
        # Per binary row, allow for the signed adjacency, triangle and address
        # maps. One sorted scratch row is live at a time in the second pass.
        meter.reserve(100*sum(len(row)==2 for row in raw) + 12*max(map(len,raw),default=0) + 128)
    # The binary part must be exactly the three mutual exclusions of each disjoint choice triple.
    adjacent, signs = {}, {}
    for row in raw:
        meter.visit('check_signed_nae_row', 5*len(row)+4)
        if len(row) < 2 or any(type(lit) is not int or lit == 0 for lit in row):
            return None
        if len({abs(lit) for lit in row}) != len(row):
            return None
        if len(row) == 2:
            for a,b in (row, row[::-1]):
                if signs.setdefault(abs(a), -a) != -a:
                    return None
                adjacent.setdefault(abs(a), set()).add(abs(b))
    triples, position = [], {}
    meter.visit('find_nae_mutex_triangles', (12+len(signs).bit_length())*len(signs))
    for v in sorted(signs):
        if signs[v] in position:
            continue
        vs = {v} | adjacent[v]
        if len(vs) != 3 or any(adjacent[u] != vs-{u} for u in vs):
            return None
        names = tuple(signs[u] for u in sorted(vs))
        position.update((name,(len(triples),i)) for i,name in enumerate(names))
        triples.append(names)
    present, scopes, pairs = set(), {}, {}
    for clause in raw:
        if len(clause) == 2:
            continue
        meter.visit('bind_nae_clause_roles', (9+len(clause).bit_length())*len(clause))
        if all(lit in position for lit in clause):
            v = position[clause[0]][0]
            if len(clause) != 3 or any(position[lit][0] != v for lit in clause):
                return None
            present.add(v)
        elif all(-lit in position for lit in clause):
            row = sorted(position[-lit] for lit in clause)
            scope = tuple(v for v,_ in row)
            if len(set(scope)) != len(scope):
                return None
            if streamed:
                # Each scope must cover all three colors of its first vertex.
                # A global pair permutation then fixes the rest of each row.
                if scope not in scopes:
                    meter.reserve(len(scope)+14)
                u,first = row[0]
                scopes[scope] = scopes.get(scope,0) | (1 << first)
                meter.visit('stream_nae_matching_pairs', 8*len(scope))
                for v,c in row[1:]:
                    key = (u,v)
                    if key not in pairs:
                        meter.reserve(24)
                    pairs[key] = pairs.get(key,0) | (1 << (3*first+c))
            else:
                scopes.setdefault(scope, set()).add(tuple(c for _,c in row))
        else:
            return None
    if len(present) != len(triples):
        return None

    # Each scope contributes a matching from its first local alphabet onto every other.
    # Shared scopes must induce consistent transport around all cycles.
    if streamed:
        meter.visit('check_streamed_nae_matchings', 3*len(scopes) + 4*len(pairs))
        if (any(seen != 7 for seen in scopes.values())
                or any(mask not in indexed.blocks.MATCHINGS for mask in pairs.values())):
            return None
    else:
        for scope, rows in scopes.items():
            meter.visit('verify_nae_matchings', 22*len(scope))
            if len(rows) != 3:
                return None
            for i in range(1,len(scope)):
                key = (scope[0], scope[i])
                mask = 0
                for row in rows:
                    mask |= 1 << (3*row[0]+row[i])
                if mask not in indexed.blocks.MATCHINGS or pairs.setdefault(key,mask) != mask:
                    return None
    roots = [(u,v,indexed.Edge((),mask)) for (u,v),mask in pairs.items()]
    frames = boundary.single.aligned_color_frames(len(triples), roots, meter)
    if frames is None:
        return None
    choices = tuple(tuple(row[c] for c in frame) for row,frame in zip(triples,frames))
    return choices, tuple(scopes)


def compile_signed_nae(clauses, meter, *, scheme='abelian'):
    """Return None outside the verified encoding. Each signed domain has three private choices."""
    arithmetic = {'explicit':None, 'cyclic':boundary.generators.recover_cyclic,
                  'abelian':boundary.abelian.recover, 'abelian-table':boundary.abelian.recover_table,
                  'group':boundary.ordered_group.recover, 'latin-tree':boundary.latin_tree.recover,
                  'count-layer':boundary.count_layer.recover, 'weight-set':boundary.weight_set.recover,
                  'block-counts':boundary.block_counts.recover, 'quadratic':boundary.quadratic.recover,
                  'quadratic-edits':boundary.quadratic_edits.recover, 'cubic':boundary.polynomial.recover,
                  'cubic-core':boundary.cubic_core.recover}
    if scheme not in arithmetic:
        raise ValueError('unknown NAE evaluator')
    with indexed.workspace(meter):
        rows = []
        source_words = 4
        for row in clauses:
            meter.reserve(7 + len(row))
            meter.visit('read_signed_nae_source', 3+len(row))
            rows.append(tuple(row))
            source_words += 5 + len(row)
        raw = tuple(rows)
        with indexed.workspace(meter):
            materialized_words = 10*source_words + 20
            streamed = meter.live + materialized_words > meter.limits.storage
            if not streamed:
                meter.reserve(materialized_words)
            decoded = _decode(raw, meter, streamed=streamed)
        if decoded is None:
            return None
        choices, scopes = decoded
        meter.visit('store_signed_nae_binding', 15*len(choices)+6*len(scopes))
        words = 8+sum(8+len(s) for s in scopes)
        # The decoder's maps and frame graph are gone. Keep its returned scopes
        # and choices, the explicit table, and the address map live during compression.
        binding_words = 32*len(choices) + 12
        meter.reserve(words + len(scopes) + binding_words + 4)
        address = {abs(lit):(v,c,lit) for v,row in enumerate(choices) for c,lit in enumerate(row)}
        table = boundary.FactorTable(len(choices),tuple((s,True,None) for s in scopes),words)
        if arithmetic[scheme] is not None:
            try:
                candidate = boundary.generators.compress_factors(table, meter, arithmetic[scheme])
                if candidate is not table:
                    meter.reserve(candidate.words)
                    table = candidate
            except indexed.frontier.packed.LimitReached:
                pass  # The fully verified explicit factors already fit in the reserved workspace.
        owned = source_words + binding_words + table.words
        result = SignedNAE(raw, choices, address, table, owned)
    meter.reserve(owned)
    return result
