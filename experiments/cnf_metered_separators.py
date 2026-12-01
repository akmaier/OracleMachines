"""Meter narrow choice and Boolean separators and reuse identical local transitions."""
from collections import Counter
from itertools import combinations, product
from math import prod

from experiments import cnf_boolean_separator as boolean
from experiments import cnf_choice_separator as choice
from experiments import cnf_triangular_exclusions as previous
from experiments import cnf_packed_branch_projection as packed

matching = previous.matching
FORMAT = 'cnf-sparse-empty-separator-v1'
BAG_LIMIT = 256
MAX_CLAUSES = 512
MAX_ARITY = 8
DEAD = 255


def normalize(source, meter):
    if len(source)>MAX_CLAUSES:
        return None
    size = 0
    for raw in source:
        meter.visit('screen_separator_clause')
        if type(raw) not in (list,tuple):
            raise ValueError('Invalid clause')
        if len(raw)>MAX_ARITY:
            return None
        size += 1+len(raw)
    meter.reserve(10*size+8)
    meter.visit('normalize_separator_source',size*(7+MAX_ARITY.bit_length()+len(source).bit_length()))
    clauses = choice.prior.prior.capacity.canonical(source,Counter())
    names = {abs(v) for row in clauses for v in row}
    if not names or len(clauses)>4*len(names) or () in clauses:
        return None
    return clauses,names


def bind_choices(clauses,meter,*,subset=False):
    """Replace disjoint wide signed demands by variables with one value per literal."""
    size = sum(1+len(c) for c in clauses)
    meter.visit('index_signed_choices',12*size)
    meter.reserve(5*size)
    rows = [c for c in clauses if len(c)>2]
    owner = {lit:i for i,row in enumerate(rows) for lit in row}
    if not rows or len({abs(v) for v in owner})!=sum(map(len,rows)):
        return None
    graph = {i:set() for i in range(len(rows))}
    conflicts = set()
    dropped = False
    for clause in clauses:
        if len(clause)>2:
            continue
        if len(clause)!=2 or any(-v not in owner for v in clause):
            if subset:
                dropped = True
                continue
            return None
        a,b = (-v for v in clause)
        conflicts.add(tuple(sorted((a,b))))
        i,j = owner[a],owner[b]
        if i!=j:
            graph[i].add(j)
            graph[j].add(i)
    if subset and not dropped:
        return None
    return 'choice',dict(enumerate(rows)),graph,conflicts


def representation(clauses,names,meter,*,boolean_only=False):
    if not boolean_only:
        bound = bind_choices(clauses,meter)
        if bound is not None:
            return bound
    size = sum(1+len(row) for row in clauses)
    pair_count = sum(len(c)*(len(c)-1)//2 for c in clauses)
    meter.reserve(4*pair_count+5*len(names))
    meter.visit('bind_boolean_graph',size*3+6*pair_count)
    graph = {v:set() for v in sorted(names)}
    for row in clauses:
        for a,b in combinations(map(abs,row),2):
            graph[a].add(b)
            graph[b].add(a)
    return 'boolean',{v:(False,True) for v in graph},graph,clauses


def checked_choices(clauses,meter,*,subset):
    """Rebuild the claimed choice system from actual source clauses using the archived checker."""
    size = sum(1+len(c) for c in clauses)
    meter.reserve(5*size)
    meter.visit('verify_choice_source',12*size)
    demands = [list(c) for c in clauses if len(c)>2]
    if not demands:
        raise ValueError('Missing signed demands')
    if subset:
        owners = {v for row in demands for v in row}
        clauses = [c for c in clauses if len(c)>2 or (len(c)==2 and all(-v in owners for v in c))]
    # The archived layout checks each demand by membership in the canonical sequence.
    meter.visit('verify_choice_layout',size*(12+len(clauses).bit_length())
                +len(demands)*len(clauses)*(1+max(map(len,demands))))
    domains,graph,conflicts = choice.prior.layout(clauses,demands,Counter())
    return 'choice',dict(enumerate(domains)),graph,conflicts


def try_choice_subset(clauses,meter,reuse):
    bound = bind_choices(clauses,meter,subset=True)
    if bound is None:
        return None
    plan = schedule(bound[2],bound[1],meter)
    if plan is None:
        return None
    _,proof = eliminate(bound,plan,meter,reuse)
    if proof['format']==FORMAT:
        proof['kind'] = 'choice-subset'
        return 'choice-subset-empty',proof

    # A model of a subset needs an extension. Set unowned pure literals true,
    # and accept this candidate only after checking every original constraint.
    size = sum(1+len(c) for c in clauses)
    meter.reserve(3*size)
    meter.visit('extend_choice_subset',14*size)
    witness = set(proof['literals'])
    fixed = {abs(v) for v in witness}
    present = {v for c in clauses for v in c}
    witness.update(v for v in present if abs(v) not in fixed and -v not in present)
    if all(any(v in witness for v in c) for c in clauses):
        meter.visit('sort_subset_model',len(witness)*(1+len(witness).bit_length()))
        return 'choice-subset-model',dict(format=previous.CUBE,literals=sorted(witness,key=abs))
    return None


def schedule(graph,domains,meter,given=None):
    """Simulate fill for the proposed order, bounding each Cartesian bag before expansion."""
    n = len(graph)
    meter.reserve(18*n+4*sum(map(len,graph.values())))
    if given is not None:
        meter.visit('check_separator_order',(6+n.bit_length())*n)
        if (type(given) is not list or len(given)!=n or any(type(v) is not int for v in given)
                or set(given)!=graph.keys()):
            raise ValueError('Invalid elimination order')
    adjacency = {v:set(neighbors) for v,neighbors in graph.items()}
    order,scopes = [],[]
    while adjacency:
        if given is None:
            meter.visit('choose_sparse_vertex',4*len(adjacency))
            v = min(adjacency,key=lambda u:(len(adjacency[u]),u))
        else:
            v = given[len(order)]
        neighbors = adjacency.pop(v)
        width = len(neighbors)
        meter.visit('screen_sparse_bag',3+3*width)
        if prod(len(domains[u]) for u in neighbors)*len(domains[v])>BAG_LIMIT:
            return None
        for a,b in combinations(neighbors,2):
            meter.visit('fill_sparse_edge',5)
            if b not in adjacency[a]:
                meter.reserve(4)
                adjacency[a].add(b)
                adjacency[b].add(a)
        for u in neighbors:
            adjacency[u].remove(v)
        order.append(v)
        scopes.append(neighbors)
    rank = {v:i for i,v in enumerate(order)}
    seps,children = [],[[] for _ in order]
    for i,neighbors in enumerate(scopes):
        meter.visit('order_sparse_scope',4+len(neighbors)*(3+len(neighbors).bit_length()))
        sep = sorted(neighbors,key=rank.__getitem__)
        seps.append(sep)
        if sep:
            children[rank[sep[0]]].append(i)
    return order,rank,seps,children


def forbidden_buckets(kind,domains,constraints,rank,meter):
    """Encode local forbidden tuples as (vertex, index in that vertex's domain)."""
    meter.reserve(3*len(domains)+sum(2+3*len(c) for c in constraints))
    buckets = [[] for _ in domains]
    if kind=='choice':
        address = {lit:(v,i) for v,row in domains.items() for i,lit in enumerate(row)}
        for a,b in constraints:
            meter.visit('place_choice_conflict',9)
            x,y = address[a],address[b]
            if x[0]!=y[0]:
                buckets[min(rank[x[0]],rank[y[0]])].append((x,y))
    else:
        for clause in constraints:
            meter.visit('place_boolean_clause',3+5*len(clause))
            term = tuple((abs(lit),int(lit<0)) for lit in clause)
            buckets[min(rank[v] for v,_ in term)].append(term)
    return buckets


def transition(sizes,forbidden,incoming,meter):
    """Tabulate a witness digit and a feasibility bit per separator assignment."""
    rows = prod(sizes[1:])
    meter.reserve(12+4*((rows+7)//8))
    witnesses = bytearray([DEAD])*rows
    for index,suffix in enumerate(product(*(range(n) for n in sizes[1:]))):
        for digit in range(sizes[0]):
            values = (digit,*suffix)
            meter.visit('sparse_assignment',3+len(values))
            valid = True
            for term in forbidden:
                meter.visit('test_sparse_conflict',1+3*len(term))
                if all(values[p]==d for p,d in term):
                    valid = False
                    break
            if valid:
                for coords,live in incoming:
                    position = 0
                    meter.visit('read_child_relation',3+4*len(coords))
                    for p in coords:
                        position = position*sizes[p]+values[p]
                    if not live[position]:
                        valid = False
                        break
            if valid:
                witnesses[index] = digit
                break
    meter.visit('pack_sparse_relation',3*rows)
    return bytes(witnesses),bytes(d!=DEAD for d in witnesses)


def eliminate(bound,plan,meter,reuse):
    kind,domains,_,constraints = bound
    order,rank,seps,children = plan
    buckets = forbidden_buckets(kind,domains,constraints,rank,meter)
    cache,tables = {},[]
    for i,v in enumerate(order):
        bag = [v,*seps[i]]
        position = {u:p for p,u in enumerate(bag)}
        sizes = tuple(len(domains[u]) for u in bag)
        rows = buckets[i]
        # Sorting removes dependence on source order. The key includes child scope
        # positions as well as every feasibility bit, not just child cardinality.
        meter.reserve(6+3*len(bag)+4*len(rows)+sum(2*len(t) for t in rows))
        meter.visit('number_local_constraints',5*len(bag)+sum((5+len(t).bit_length()+len(rows).bit_length())*len(t) for t in rows))
        terms = tuple(sorted(tuple(sorted((position[u],d) for u,d in t)) for t in rows))
        incoming = []
        for c in children[i]:
            coords = tuple(position[u] for u in seps[c])
            live = tables[c][1]
            meter.reserve(3+len(coords))
            meter.visit('bind_child_scope',3+3*len(coords))
            incoming.append((coords,live))
        if reuse:
            words = sum(2+len(coords)+(len(live)+7)//8 for coords,live in incoming)
            meter.visit('compare_sparse_template',(3+len(incoming).bit_length())*words+len(bag)+sum(2+len(t) for t in terms))
            incoming.sort()
            key = sizes,terms,tuple(incoming)
            table = cache.get(key)
        else:
            table = None
        if table is None:
            table = transition(sizes,terms,incoming,meter)
            meter.visit('built_sparse_table')
            if reuse:
                cache[key] = table
        else:
            meter.visit('reused_sparse_table')
        tables.append(table)
        meter.visit('scan_live_relation',1+len(table[1]))
        if not any(table[1]):
            return kind+'-separator-empty',dict(format=FORMAT,kind=kind,order=order,stop=i)
    digits = {}
    for i in reversed(range(len(order))):
        index = 0
        for u in seps[i]:
            index = index*len(domains[u])+digits[u]
        meter.visit('trace_sparse_witness',3+4*len(seps[i]))
        digits[order[i]] = tables[i][0][index]
    if kind=='choice':
        true = {abs(lit):lit<0 for row in domains.values() for lit in row}
        for v,d in digits.items():
            lit = domains[v][d]
            true[abs(lit)] = lit>0
    else:
        true = {v:bool(d) for v,d in digits.items()}
    meter.visit('emit_sparse_model',(7+len(true).bit_length())*len(true))
    return kind+'-separator-model',dict(format=previous.CUBE,literals=[v if true[v] else -v for v in sorted(true)])


def propose(source,meter,depth=matching.DEPTH,*,reuse=True,boolean_only=False):
    result = None
    if len(source)<=MAX_CLAUSES:
        with matching.cells.workspace(meter):
            parsed = normalize(source,meter)
            if parsed is not None:
                bound = representation(*parsed,meter,boolean_only=boolean_only)
                plan = schedule(bound[2],bound[1],meter)
                if plan is not None:
                    result = eliminate(bound,plan,meter,reuse)
                elif bound[0]=='boolean' and not boolean_only:
                    result = try_choice_subset(parsed[0],meter,reuse)
    if result is None:
        return previous.propose(source,meter,depth)
    mode,proof = result
    words = evidence_words(proof)
    meter.reserve(words)
    meter.visit('retain_evidence',words)
    return mode,proof


def evidence_words(proof):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        return 8+len(proof['order'])
    return previous.evidence_words(proof)


def check_empty(source,proof,meter):
    if set(proof)!={'format','kind','order','stop'} or proof['kind'] not in ('choice','boolean','choice-subset'):
        raise ValueError('Invalid separator refutation')
    kind,stop = proof['kind'],proof['stop']
    if type(stop) is not int:
        raise ValueError('Invalid separator refutation fields')
    parsed = normalize(source,meter)
    if parsed is None:
        raise ValueError('Source outside sparse representation')
    if kind=='boolean':
        _,domains,graph,constraints = representation(*parsed,meter,boolean_only=True)
    else:
        _,domains,graph,constraints = checked_choices(parsed[0],meter,subset=kind=='choice-subset')
        kind = 'choice'
    plan = schedule(graph,domains,meter,proof['order'])
    if plan is None or not 0<=stop<len(domains):
        raise ValueError('Invalid separator prefix')
    order,rank,seps,children = plan
    buckets = [[] for _ in order]
    for i,v in enumerate(order):
        bag = {v,*seps[i]}
        meter.visit('verify_sparse_scope',4+3*len(bag)+3*len(graph[v])+sum(3*len(seps[c])+2 for c in children[i]))
        if any(rank[u]>i and u not in bag for u in graph[v]):
            raise ValueError('Source edge escapes its bag')
        if any(not bag.issuperset(seps[c]) for c in children[i]):
            raise ValueError('Child separator escapes its parent bag')
    if kind=='boolean':
        for row in constraints:
            meter.visit('verify_clause_owner',3+4*len(row))
            buckets[min(rank[abs(lit)] for lit in row)].append(row)
    relations = []
    counts = Counter()
    for i in range(stop+1):
        v,sep = order[i],seps[i]
        states = prod(len(domains[u]) for u in sep)
        # Precharge every candidate and all its possible signed checks and child
        # projections before calling the independent scalar table evaluator.
        local = 8*len(sep) if kind=='choice' else sum(3+4*len(c) for c in buckets[i])
        reads = sum(4+3*len(seps[c]) for c in children[i])
        meter.visit('verify_sparse_table',states*(7+4*len(sep)+len(domains[v])*(5+local+reads)))
        meter.reserve((12+3*len(sep))*states+6)
        if kind=='choice':
            rows = choice.make_table(i,domains,order,seps,children,relations,constraints,counts)
        else:
            rows = boolean.make_table(i,order,seps,children,buckets,relations,counts)
        relations.append({tuple(row) for row in rows})
        if not rows:
            if i!=stop:
                raise ValueError('Prefix extends beyond its first empty table')
            return 'unsat'
    raise ValueError('Claimed empty separator still has feasible tuples')


def check(source,proof,meter,depth=matching.DEPTH):
    if isinstance(proof,dict) and proof.get('format')==FORMAT:
        with matching.cells.workspace(meter):
            return check_empty(source,proof,meter)
    return previous.check(source,proof,meter,depth)


def decide(source,meter,depth=matching.DEPTH,**options):
    mode,proof = propose(source,meter,depth,**options)
    return mode,matching.cells.Answer('open' if proof is None else check(source,proof,meter,depth),proof)
