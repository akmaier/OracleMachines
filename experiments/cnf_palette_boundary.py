"""Exact boundary summaries for ordinary three-coloring exteriors."""
from dataclasses import dataclass
from itertools import permutations, product

from . import cnf_palette_single_edit as single
from . import cnf_palette_generators as generators
from . import cnf_palette_abelian as abelian
from . import cnf_palette_group as ordered_group
from . import cnf_palette_latin_tree as latin_tree
from . import cnf_palette_count_layer as count_layer
from . import cnf_palette_weight_set as weight_set
from . import cnf_palette_block_counts as block_counts
from . import cnf_palette_polynomial as polynomial
from . import cnf_palette_cubic_core as cubic_core
from . import cnf_palette_quadratic as quadratic
from . import cnf_palette_quadratic_edits as quadratic_edits

indexed = single.indexed
DIGITS = indexed.DIGITS
INEQUALITY = sum(1 << (4*c) for c in DIGITS)
RELABELINGS = tuple(permutations(DIGITS))


def orbit_count(width):
    if type(width) is not int or width < 0:
        raise ValueError('invalid boundary width')
    return (3**width+3)//6 if width else 1


def representatives(width):
    """First color is 0, first different color is 1, remaining colors are unrestricted."""
    yield (0,)*width
    for i in reversed(range(1, width)):
        prefix = (0,)*i + (1,)
        for suffix in product(DIGITS, repeat=width-i-1):
            yield prefix+suffix


def orbit_index(colors):
    """Rank by the position of the first change, then by the normalized ternary suffix."""
    if any(type(c) is not int or c not in DIGITS for c in colors):
        raise ValueError('invalid boundary color')
    if not colors:
        return 0
    base = colors[0]
    for i, second in enumerate(colors):
        if second == base:
            continue
        remaining = len(colors)-i-1
        rank = (3**remaining+1)//2
        suffix = 0
        for j in range(i+1, len(colors)):
            c = colors[j]
            digit = 0 if c == base else 1 if c == second else 2
            suffix = 3*suffix+digit
        return rank+suffix
    return 0


def check_domains(width, domains):
    if len(domains) != width or any(type(mask) is not int or not 0 <= mask <= 7 for mask in domains):
        raise ValueError('expected one three-color domain per boundary vertex')


@dataclass(frozen=True)
class OrbitTable:
    width: int
    payload: bytes

    @property
    def words(self):
        return 6+(len(self.payload)+7)//8

    def includes(self, position):
        return bool(self.payload[position//8] & (1 << (position%8)))

    def point(self, colors, meter):
        if len(colors) != self.width:
            raise ValueError('expected one color per boundary vertex')
        meter.visit('rank_and_read_boundary_orbit', 12*self.width+5)
        return self.includes(orbit_index(colors))


@dataclass(frozen=True)
class ForestTable:
    width: int
    # Boundary vertices keep the first width positions. Parents follow children in order.
    order: tuple
    parent: tuple

    @property
    def words(self):
        return 8+2*len(self.order)

    def allows(self, domains, meter):
        meter.visit('read_forest_boundary', 4*self.width+1)
        check_domains(self.width, domains)
        with indexed.workspace(meter):
            meter.reserve(len(self.order)+6)
            masks = [7]*len(self.order)
            masks[:self.width] = domains
            for v in self.order:
                meter.visit('extend_forest_subtree', 9)
                allowed = masks[v]
                if not allowed:
                    return False
                if self.parent[v] >= 0 and not allowed & (allowed-1):
                    masks[self.parent[v]] &= ~allowed
        return True


@dataclass(frozen=True)
class FactorTable:
    width: int
    # Each scope can exclude the monochromatic orbit and/or an arbitrary table of orbits.
    factors: tuple
    words: int

    @staticmethod
    def _accepts(factor, colors, meter):
        scope,nonmono,table = factor
        with indexed.workspace(meter):
            meter.reserve(len(scope)+4)
            meter.visit('project_factor_point', 6*len(scope)+4)
            local = tuple(colors[i] for i in scope)
            if nonmono and all(c==local[0] for c in local):
                return False
            return table is None or table.point(local,meter)

    def point(self, colors, meter):
        meter.visit('read_factored_boundary', 4*self.width+1)
        if len(colors)!=self.width or any(type(c) is not int or c not in DIGITS for c in colors):
            raise ValueError('invalid boundary colors')
        return all(self._accepts(factor,colors,meter) for factor in self.factors)

    def with_relations(self, domains, relations, meter):
        """Search only the boundary. Test each constraint as soon as its last color is assigned."""
        with indexed.workspace(meter):
            meter.reserve(18*self.width+8*len(relations)+4*len(self.factors)+20)
            meter.visit('order_boundary_search', (10+self.width.bit_length())*self.width)
            order = sorted(range(self.width),key=lambda v:domains[v].bit_count())
            rank = {v:i for i,v in enumerate(order)}
            by_edge = [[] for _ in order]
            by_factor = [[] for _ in order]
            colors = [0]*self.width
            for u,v,mask in relations:
                meter.visit('schedule_boundary_edge',8)
                if mask:
                    by_edge[max(rank[u],rank[v])].append((u,v,mask))
            for factor in self.factors:
                scope = factor[0]
                meter.visit('schedule_exterior_factor',4*len(scope)+2)
                if scope:
                    by_factor[max(rank[v] for v in scope)].append(factor)
                elif not self._accepts(factor,colors,meter):
                    return False
            if not order:
                return True
            depth = 0
            remaining = [domains[v] for v in order]
            while depth>=0:
                meter.visit('advance_boundary_search',4)
                if not remaining[depth]:
                    depth -= 1
                    continue
                bit = remaining[depth] & -remaining[depth]
                remaining[depth] ^= bit
                meter.visit('boundary_search_candidates')
                colors[order[depth]] = bit.bit_length()-1
                meter.visit('try_boundary_color',7+7*len(by_edge[depth]))
                if any(mask & (1<<(3*colors[u]+colors[v])) for u,v,mask in by_edge[depth]):
                    continue
                if any(not self._accepts(factor,colors,meter) for factor in by_factor[depth]):
                    continue
                depth += 1
                if depth==len(order):
                    return True
                remaining[depth] = domains[order[depth]]
        return False


class ColorExterior:
    """A verified simple inequality graph and an ordered list of distinct named vertices."""
    def __init__(self, size, edges, boundary, meter):
        if type(size) is not int or size < 0:
            raise ValueError('invalid exterior size')
        meter.reserve(8*size+4*len(boundary)+12)
        meter.visit('bind_graph_boundary', 4*size+4*len(boundary))
        self.size = size
        self.boundary = tuple(boundary)
        if (any(type(v) is not int or not 0 <= v < size for v in boundary)
                or len(set(boundary)) != len(boundary)):
            raise ValueError('invalid boundary vertices')
        self.neighbors = [set() for _ in range(size)]
        self.roots = []
        inequality = indexed.Edge((), INEQUALITY)
        for u,v in edges:
            meter.visit('read_ordinary_edge', 12)
            if type(u) is not int or type(v) is not int or not (0 <= u < size and 0 <= v < size) or u == v:
                raise ValueError('expected a simple loopless graph')
            if v not in self.neighbors[u]:
                meter.reserve(14)
                self.neighbors[u].add(v)
                self.neighbors[v].add(u)
                self.roots.append((*indexed.pair(u,v), inequality))
        self.words = 8*size+4*len(boundary)+12+14*len(self.roots)

    def extension(self, domains, meter):
        """One checked model from the existing residual solver, or None."""
        with indexed.workspace(meter):
            meter.visit('bind_boundary_domains', 8*len(self.boundary)+len(self.roots))
            check_domains(len(self.boundary), domains)
            if 0 in domains:
                return None
            meter.reserve(10*len(domains)+len(self.roots)+self.size+10)
            roots = self.roots.copy()
            for v,mask in zip(self.boundary, domains):
                if mask != 7:
                    forbidden = sum(7 << (3*c) for c in DIGITS if not mask & (1<<c))
                    roots.append((v, self.size, indexed.Edge((), forbidden)))
            meter.visit('solve_pinned_exterior')
            model = indexed.residual_model(self.size+1, roots, meter)
            return model[:-1] if model is not None else None

    def compile_orbits(self, meter):
        width = len(self.boundary)
        with indexed.workspace(meter):
            meter.visit('size_boundary_orbits', 4*width+1)
            octets = (orbit_count(width)+7)//8
            meter.reserve(2*((octets+7)//8)+6*width+16)
            data = bytearray(octets)
            for i,colors in enumerate(representatives(width)):
                meter.visit('orbit_representatives_probed')
                meter.visit('probe_boundary_representative', 9*width+6)
                if self.extension(tuple(1<<c for c in colors), meter) is not None:
                    data[i//8] |= 1 << (i%8)
            table = OrbitTable(width, bytes(data))
        meter.reserve(table.words)
        return table

    def compile_forest(self, meter, *, prune=True):
        """Forget unmarked vertices of degree at most two, then certify acyclicity."""
        with indexed.workspace(meter):
            meter.reserve(24*self.size+4*len(self.roots)+12)
            meter.visit('initialize_boundary_forest', 10*self.size+2*len(self.roots))
            marked = set(self.boundary)
            degree = [len(peers) for peers in self.neighbors]
            if prune:
                todo = [v for v in range(self.size) if v not in marked and degree[v] <= 2]
                while todo:
                    v = todo.pop()
                    degree[v] = -1
                    for u in self.neighbors[v]:
                        meter.visit('peel_unmarked_incidence', 6)
                        if degree[u] >= 0:
                            degree[u] -= 1
                            if degree[u] == 2 and u not in marked:
                                todo.append(u)
            vertices = self.boundary+tuple(v for v,d in enumerate(degree) if d >= 0 and v not in marked)
            position = {v:i for i,v in enumerate(vertices)}
            parent = [-2]*len(vertices)
            order = []
            for root in range(len(vertices)):
                if parent[root] != -2:
                    continue
                parent[root] = -1
                stack = [root]
                while stack:
                    i = stack.pop()
                    order.append(i)
                    for u in self.neighbors[vertices[i]]:
                        meter.visit('check_boundary_forest_edge', 7)
                        j = position.get(u)
                        if j is None or j == parent[i]:
                            continue
                        if parent[j] != -2:
                            return None
                        parent[j] = i
                        stack.append(j)
            meter.visit('store_boundary_forest', 5*len(vertices)+1)
            result = ForestTable(len(self.boundary), tuple(reversed(order)), tuple(parent))
        meter.reserve(result.words)
        return result


    def _cycle_contacts(self, vertices, pos, meter):
        """Trim trees from a connected unicyclic interior with one external tap per vertex."""
        with indexed.workspace(meter):
            meter.reserve(8*len(vertices)+8)
            meter.visit('index_unicyclic_branches',7*len(vertices))
            degree = {v:len(self.neighbors[v])-1 for v in vertices}
            leaves = [v for v in vertices if degree[v]==1]
            while leaves:
                v = leaves.pop()
                del degree[v]
                for u in self.neighbors[v]:
                    meter.visit('remove_tapped_leaf',5)
                    if u in degree:
                        degree[u] -= 1
                        if degree[u]==1:
                            leaves.append(u)
            if len(degree)%2==0:
                return ()
            contacts = set()
            for v in degree:
                for u in self.neighbors[v]:
                    meter.visit('read_surviving_cycle_tap',4)
                    if u in pos:
                        contacts.add(pos[u])
            meter.visit('order_surviving_taps',(3+len(contacts).bit_length())*len(contacts))
            return tuple(sorted(contacts))

    def compile_factors(self, meter):
        """Project components after removing the boundary; conjoin factors on equal scopes."""
        with indexed.workspace(meter):
            meter.reserve(16*self.size+5*len(self.roots)+24)
            meter.visit('separate_boundary_components', 10*self.size+6*len(self.roots))
            pos = {v:i for i,v in enumerate(self.boundary)}
            factors = {}

            def merge(scope, nonmono=False, table=None):
                if scope not in factors:
                    meter.reserve(16+len(scope))
                    factors[scope] = False,None
                was,old = factors[scope]
                if table is not None:
                    meter.reserve(table.words)
                    if old is not None:
                        meter.visit('intersect_local_orbit_tables', 3*len(old.payload))
                        table = OrbitTable(len(scope),bytes(a & b for a,b in zip(old.payload,table.payload)))
                        meter.release(old.words)
                factors[scope] = (was or nonmono, old if table is None else table)

            for u,v,_ in self.roots:
                if u in pos and v in pos:
                    merge(indexed.pair(pos[u],pos[v]),nonmono=True)
            visited = set(pos)
            for root in range(self.size):
                if root in visited:
                    continue
                vertices,contacts = [],set()
                stack = [root]
                visited.add(root)
                cycle = one_tap = True
                incidences = 0
                while stack:
                    v = stack.pop()
                    vertices.append(v)
                    internal = attached = 0
                    for u in self.neighbors[v]:
                        meter.visit('read_factor_incidence', 8)
                        if u in pos:
                            attached += 1
                            contacts.add(pos[u])
                        else:
                            internal += 1
                            if u not in visited:
                                visited.add(u)
                                stack.append(u)
                    cycle &= internal==2 and attached==1
                    one_tap &= attached==1
                    incidences += internal
                meter.visit('order_factor_ports', (3+len(contacts).bit_length())*len(contacts))
                scope = tuple(sorted(contacts))
                if cycle:
                    meter.visit('recognized_tapped_cycles')
                    meter.visit('verify_tapped_cycle',len(vertices)+1)
                    # Each cycle vertex loses exactly its attached terminal's color.
                    # Nonidentical two-color lists always color a cycle; identical
                    # lists do so exactly at even length.
                    if len(vertices)%2:
                        merge(scope,nonmono=True)
                    continue
                if one_tap and incidences<=2*len(vertices):
                    # A tapped tree always extends. In a unicyclic interior only its
                    # cycle matters; each removed leaf can avoid its tap and parent.
                    meter.visit('recognize_tapped_tree_or_unicycle',4)
                    if incidences==2*len(vertices):
                        surviving = self._cycle_contacts(vertices,pos,meter)
                        if surviving:
                            merge(surviving,nonmono=True)
                    continue
                meter.visit('project_unrecognized_component',1)
                with indexed.workspace(meter):
                    meter.reserve(6*(len(scope)+len(vertices))+8)
                    meter.visit('bind_factor_subgraph', 7*(len(scope)+len(vertices)))
                    nodes = tuple(self.boundary[i] for i in scope)+tuple(vertices)
                    index = {v:i for i,v in enumerate(nodes)}
                    edges = ((index[v],index[u]) for v in vertices for u in self.neighbors[v]
                             if u in pos or v<u)
                    local = ColorExterior(len(nodes),edges,range(len(scope)),meter)
                    table = local.compile_orbits(meter)
                meter.visit('check_universal_factor', 3*len(table.payload)+3)
                if sum(x.bit_count() for x in table.payload)!=orbit_count(len(scope)):
                    merge(scope,table=table)
            records = tuple((scope,nonmono,table) for scope,(nonmono,table) in factors.items())
            words = 8+sum(8+len(s)+(table.words if table is not None else 0) for s,_,table in records)
            result = FactorTable(len(self.boundary),records,words)
        meter.reserve(words)
        return result


    def compile_structure(self, meter):
        tree = self.compile_forest(meter)
        return tree if tree is not None else self.compile_factors(meter)

    def compile_generators(self, meter, arithmetic=generators.recover_cyclic):
        with indexed.workspace(meter):
            explicit = self.compile_factors(meter)
            try:
                compact = generators.compress_factors(explicit, meter, arithmetic)
            except indexed.frontier.packed.LimitReached:
                # The exact factors already fit. Optional recognition retains its charges.
                compact = explicit
        meter.reserve(compact.words)
        return compact


def native_ports(ports, width, values, meter):
    """Transport all masks once and collect their necessary unary restrictions."""
    meter.reserve(8*len(ports)+width+8)
    domains = [7]*width
    relations = []
    rectangular = True
    for register,u,v,codes in ports:
        meter.visit('factor_active_ternary_mask', 90)
        allowed = sum(1<<j for j,bit in enumerate(codes) if not values[register] & bit)
        left = right = 0
        for j in range(9):
            if allowed & (1<<j):
                left |= 1 << (j//3)
                right |= 1 << (j%3)
        rectangular &= allowed.bit_count() == left.bit_count()*right.bit_count()
        domains[u] &= left
        domains[v] &= right
        relations.append((u,v,511 ^ allowed))
    return domains,relations,rectangular


@dataclass(frozen=True)
class BoundaryCore:
    table: object
    # (register, left boundary index, right boundary index, aligned to native pair codes)
    ports: tuple

    @property
    def words(self):
        return 6+self.table.words+15*len(self.ports)

    def decide(self, values, meter):
        with indexed.workspace(meter):
            domains,relations,rectangular = native_ports(self.ports,self.table.width,values,meter)
            meter.visit('check_boundary_domains', 5*len(domains))
            if 0 in domains:
                return False
            if isinstance(self.table, ForestTable):
                if rectangular:
                    return self.table.allows(domains,meter)
                meter.reserve(8*(len(self.table.order)+len(relations))+8)
                meter.visit('rebuild_compressed_forest', 10*(len(self.table.order)+len(relations)))
                inequality = indexed.Edge((),INEQUALITY)
                roots = [(i,p,inequality) for i,p in enumerate(self.table.parent) if p >= 0]
                roots.extend((u,v,indexed.Edge((),mask)) for u,v,mask in relations if mask)
                return indexed.residual_model(len(self.table.order),roots,meter) is not None
            if all(d.bit_count()==1 for d in domains):
                colors = tuple(d.bit_length()-1 for d in domains)
                if not rectangular:
                    meter.visit('check_singleton_relations',7*len(relations))
                    if any(mask & (1<<(3*colors[u]+colors[v])) for u,v,mask in relations):
                        return False
                return self.table.point(colors,meter)
            if isinstance(self.table,FactorTable):
                return self.table.with_relations(domains,relations,meter)
            meter.reserve(4*self.table.width+14)
            for i,colors in enumerate(representatives(self.table.width)):
                meter.visit('visit_boundary_orbit', 5+self.table.width)
                if self.table.includes(i):
                    for perm in RELABELINGS:
                        for u,v,mask in relations:
                            meter.visit('test_boundary_pair', 9)
                            if mask & (1 << (3*perm[colors[u]] + perm[colors[v]])):
                                break
                        else:
                            return True
        return False


def compile_boundary_core(size, roots, scheme, meter):
    """Compile the fixed exterior of the marked forest when its color names align."""
    with indexed.workspace(meter):
        meter.reserve(16*len(roots)+6*size+12)
        meter.visit('split_ordinary_exterior', 10*len(roots)+size)
        fixed = [(u,v,indexed.Edge((),mask)) for u,v,child,mask in roots if child is None and mask]
        frames = single.aligned_color_frames(size, fixed, meter)
        if frames is None:
            return None
        active = [(u,v,child) for u,v,child,_ in roots if child is not None]
        named = tuple(dict.fromkeys(v for u,v,_ in active for v in (u,v)))
        graph = ColorExterior(size, ((u,v) for u,v,_ in fixed), named, meter)
        compiler = {'forest':graph.compile_forest,'orbit':graph.compile_orbits,'factors':graph.compile_factors,
                    'structure':graph.compile_structure,'generators':graph.compile_generators,
                    'abelian':lambda m:graph.compile_generators(m, abelian.recover),
                    'abelian-table':lambda m:graph.compile_generators(m, abelian.recover_table),
                    'group':lambda m:graph.compile_generators(m, ordered_group.recover),
                    'latin-tree':lambda m:graph.compile_generators(m, latin_tree.recover),
                    'count-layer':lambda m:graph.compile_generators(m, count_layer.recover),
                    'weight-set':lambda m:graph.compile_generators(m, weight_set.recover),
                    'block-counts':lambda m:graph.compile_generators(m, block_counts.recover),
                    'quadratic':lambda m:graph.compile_generators(m, quadratic.recover),
                    'quadratic-edits':lambda m:graph.compile_generators(m, quadratic_edits.recover),
                    'cubic':lambda m:graph.compile_generators(m, polynomial.recover),
                    'cubic-core':lambda m:graph.compile_generators(m, cubic_core.recover)}
        table = compiler[scheme](meter)
        if table is None:
            return None
        pos = {v:i for i,v in enumerate(named)}
        ports = []
        for u,v,child in active:
            meter.visit('align_active_boundary_pair', 40)
            codes = tuple(1 << (3*a+b) for a in frames[u] for b in frames[v])
            ports.append((child,pos[u],pos[v],codes))
        result = BoundaryCore(table, tuple(ports))
    meter.reserve(result.words)
    return result
