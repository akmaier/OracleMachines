"""Incremental, versioned ternary block elimination on verified, stable edge scopes."""
from contextlib import contextmanager
from dataclasses import dataclass
from threading import RLock

from . import cnf_palette_blocks as blocks
from . import cnf_palette_frontier as frontier

Meter = frontier.packed.Meter
workspace = frontier.linked.workspace
UNKNOWN = object()
DIGITS = (0, 1, 2)


def pair(u,v):
    return (u,v) if u<v else (v,u)


def transpose(mask):
    return sum(((mask >> (3*i+j)) & 1) << (3*j+i) for i in DIGITS for j in DIGITS)


@dataclass(eq=False)
class Edge:
    # Each forbidden bit has one support per contributing source or projected factor.
    counts: tuple
    mask: int = 0
    reader: object = None

    def replacement(self, old, new, meter):
        meter.visit('replace_edge_support', 40)
        counts = tuple(n + ((new>>i)&1) - ((old>>i)&1) for i,n in enumerate(self.counts))
        return counts, sum(1<<i for i,n in enumerate(counts) if n)


class Block:
    def __init__(self,nodes,edges,output):
        self.nodes = nodes
        self.edges = edges
        self.output = output
        self.mask = 0
        self.record = None

    def description(self,meter,changed=None,new_mask=0):
        rows = []
        for inputs in self.edges:
            row = []
            for slot,reverse in inputs:
                value = new_mask if slot is changed else slot.mask
                meter.visit('read_indexed_mask', 30 if reverse else 3)
                row.append(transpose(value) if reverse else value)
            rows.append(tuple(row))
        return blocks.normalize(self.nodes,[DIGITS]*6,rows,meter)

    def compile(self,cache,meter,training,changed=None,new_mask=0):
        nodes,domains,key = self.description(meter,changed,new_mask)
        meter.visit('retrieve_indexed_table',24)
        table = cache.get(key)
        hit = table is not None
        if not hit:
            table = blocks.compile_table(key,meter)
            if training:
                meter.reserve(104)
                cache[key] = table
        meter.visit('decode_indexed_terminal_mask',42)
        mask = sum(1 << (3*domains[0][i//3]+domains[1][i%3])
                   for i,w in enumerate(table) if w is None)
        return mask,(nodes,domains,table),hit


def residual_model(k,roots,meter):
    """Solve and check one residual graph in its original vertex order."""
    meter.reserve(18*k+84*len(roots)+8)
    meter.visit('materialize_residual',7*k+36*len(roots))
    domains = [tuple(range(3*v,3*v+3)) for v in range(k)]
    graph,denied = [set() for _ in domains],set()
    for u,v,slot in roots:
        if slot.mask:
            graph[u].add(v)
            graph[v].add(u)
            for c,d in ((i//3,i%3) for i in range(9) if slot.mask & (1<<i)):
                x,y = domains[u][c],domains[v][d]
                denied.update(((x,y),(y,x)))
    root = frontier.projected_model(domains,graph,denied,meter,{},lambda _: None,
                                    scheme='cover-mixed',order_policy='layers',merge=True)
    if root is not None:
        meter.visit('verify_residual_model',6*k+6*len(roots))
        if any(c not in dom for c,dom in zip(root,domains)) or len(root)!=k:
            raise AssertionError('invalid residual domain')
        root = tuple(c%3 for c in root)
        if any(slot.mask & (1<<(3*root[u]+root[v])) for u,v,slot in roots):
            raise AssertionError('invalid residual relation')
    return root


class BlockIndex:
    """Edges use stable vertex IDs and digits 0..2. Edits and queries serialize on this index."""

    def __init__(self,n,source_masks,meter):
        if type(n) is not int or n<0:
            raise ValueError('invalid palette size')
        self.lock = RLock()
        self.revision = 0
        self.trial_token = None
        self.n = n
        self.training = {}
        self.history = []
        self.root_model = UNKNOWN
        self.source = {}
        self.slots = {}
        meter.reserve(7*n+32)
        graph = [set() for _ in range(n)]
        for (u,v),mask in source_masks.items():
            if any(type(x) is not int for x in (u,v,mask)) or not (0<=u<v<n and 0<=mask<512):
                raise ValueError('invalid source scope or mask')
            meter.reserve(34)
            meter.visit('bind_source_scope',25)
            self.source[u,v] = mask
            self.slots[u,v] = Edge(tuple((mask>>i)&1 for i in range(9)),mask)
            graph[u].add(v)
            graph[v].add(u)
        # Bound both live layer graphs, discovery output and renumbering arrays.
        # Contraction removes nine input scopes for at most one new scope.
        scratch = 16*n+8*len(source_masks)
        meter.reserve(scratch)
        live = list(range(n))
        while True:
            with workspace(meter):
                local = blocks.discover(graph,meter,{})
            if not local:
                break
            removed = set()
            outputs = []
            for indices in local:
                nodes = tuple(live[i] for i in indices)
                x,y = nodes[:2]  # Live vertices and terminal pairs preserve source order.
                ends = (x,y)
                if ends not in self.slots:
                    meter.reserve(27)
                    self.slots[ends] = Edge((0,)*9)
                inputs = [[(self.slots[pair(u,v)],u>v) for u in nodes[:3]] for v in nodes[3:]]
                block = Block(nodes,inputs,self.slots[ends])
                meter.reserve(168)  # includes the mutable table, frames, readers and record
                meter.visit('wire_block_dependencies',78)
                for row in inputs:
                    for slot,_ in row:
                        if slot.reader is not None:
                            raise AssertionError('two consumers for a private input')
                        slot.reader = block
                block.mask,block.record,_ = block.compile(self.training,meter,True)
                out = block.output
                out.counts,out.mask = out.replacement(0,block.mask,meter)
                self.history.append(block)
                removed.update(indices[2:])
                outputs.append(indices[:2])
            meter.visit('contract_scope_graph', 8*len(live)+4*sum(map(len,graph))+6*len(outputs))
            keep = [i for i in range(len(live)) if i not in removed]
            index = {v:i for i,v in enumerate(keep)}
            neighbors = [{index[u] for u in graph[v] if u in index} for v in keep]
            for u,v in outputs:
                # A universal output can become restrictive after a later edit.
                neighbors[index[u]].add(index[v])
                neighbors[index[v]].add(index[u])
            live,graph = [live[i] for i in keep],neighbors
        self.live = live
        self.roots = [(i,j,self.slots[live[i],live[j]]) for i,g in enumerate(graph) for j in g if i<j]
        self.root_index = {v:i for i,v in enumerate(live)}
        meter.reserve(10*len(live)+5*len(self.roots))
        meter.visit('index_residual_scopes',4*len(live)+4*sum(map(len,graph)))
        meter.release(scratch)
        self.words = meter.live-512

    def request_meter(self,limits):
        """Charge the resident index to the storage cap on every warm request."""
        return Meter(history=self.words,limits=limits)

    def edit(self, edge, add, revision, meter):
        """Atomically set or clear one source exclusion. A failed edit leaves the revision intact."""
        with self.lock, workspace(meter):
            return self._edit(edge,add,revision,meter)

    @contextmanager
    def trial(self,edge,add,revision,meter):
        """Apply one hypothetical edit under lock and restore the base even on a budget stop."""
        with self._trial_state(meter) as undo:
            yield self._edit(edge,add,revision,meter,undo)

    @contextmanager
    def trial_mask(self,scope,mask,revision,meter):
        """Replace an entire named source relation for one hypothetical query."""
        with self._trial_state(meter) as undo:
            meter.visit('bind_source_replacement',16)
            if (type(revision) is not int or revision!=self.revision or scope not in self.source
                    or type(mask) is not int or not 0<=mask<512):
                raise ValueError('invalid replacement or stale revision')
            yield self._replace(scope,mask,meter,undo)

    @contextmanager
    def _trial_state(self,meter):
        with self.lock, workspace(meter):
            undo = []
            # Revisions can recur in independent hypothetical branches.
            original_token = self.trial_token
            self.trial_token = object()
            try:
                yield undo
            finally:
                self.trial_token = original_token
                if undo:
                    scope,source,root,base_revision,slots,records = undo
                    for slot,counts,mask in slots:
                        slot.counts,slot.mask = counts,mask
                    for block,mask,record in records:
                        block.mask,block.record = mask,record
                    self.source[scope] = source
                    self.root_model = root
                    self.revision = base_revision

    def _edit(self,edge,add,revision,meter,undo=None):
        if type(add) is not bool or type(revision) is not int or revision != self.revision:
            raise ValueError('invalid operation or stale revision')
        u,c,v,d = edge
        if any(type(x) is not int for x in (u,c,v,d)):
            raise ValueError('invalid named edge')
        if u>v:
            u,c,v,d = v,d,u,c
        meter.visit('bind_named_edit',18)
        if (u,v) not in self.source or c not in DIGITS or d not in DIGITS:
            raise ValueError('edit outside indexed source scopes')
        bit = 1 << (3*c+d)
        old = self.source[u,v]
        if bool(old & bit) == add:
            raise ValueError('source exclusion already in requested state')
        return self._replace((u,v),old ^ bit,meter,undo)

    def _replace(self,scope,source_mask,meter,undo):
        u,v = scope
        old = self.source[scope]
        slot,new = self.slots[u,v],source_mask
        edges,records = [],[]
        hits = 0
        root_model = self.root_model
        root_changed = False
        root_pair = (u,v)
        while True:
            meter.reserve(26)
            counts,mask = slot.replacement(old,new,meter)
            edges.append((slot,counts,mask))
            if mask == slot.mask:
                break
            block = slot.reader
            if block is None:
                root_changed = True
                # Strengthening preserves UNSAT. A prior SAT model is reusable
                # whenever its chosen terminal pair survives the replacement.
                if root_model is None and (slot.mask & ~mask):
                    root_model = UNKNOWN
                elif root_model is not None and root_model is not UNKNOWN:
                    a,b = root_pair
                    value = 3*root_model[self.root_index[a]] + root_model[self.root_index[b]]
                    if mask & (1<<value):
                        root_model = UNKNOWN
                break
            meter.reserve(168)
            new,record,hit = block.compile(self.training,meter,False,slot,mask)
            hits += int(hit)
            records.append((block,new,record))
            if new == block.mask:
                break
            root_pair = block.nodes[:2]
            slot,old = block.output,block.mask
        if undo is not None:
            # Price and save rollback before publishing even the first changed slot.
            meter.reserve(12 + 6*(len(edges)+len(records)))
            meter.visit('save_and_restore_trial', 16 + 12*(len(edges)+len(records)))
            undo.extend([(u,v), self.source[u,v], self.root_model, self.revision,
                         [(s,s.counts,s.mask) for s,_,_ in edges],
                         [(b,b.mask,b.record) for b,_,_ in records]])
        meter.visit('commit_block_edit',4+4*len(edges)+4*len(records))
        for slot,counts,mask in edges:
            slot.counts,slot.mask = counts,mask
        for block,new,record in records:
            block.mask,block.record = new,record
        self.source[u,v] = source_mask
        self.root_model = root_model
        self.revision += 1
        return dict(revision=self.revision,blocks_visited=len(records),training_hits=hits,
                    root_changed=root_changed, root_cached=root_model is not UNKNOWN)

    def answer(self,meter,*,witness=True):
        """Return the residual verdict and optionally lift and verify every source edge."""
        with self.lock:
            info = dict(revision=self.revision, root_cached=self.root_model is not UNKNOWN)
            start = meter.work
            meter.visit('read_indexed_verdict',1)
            if self.root_model is UNKNOWN:
                root = residual_model(len(self.live),self.roots,meter)
                self.root_model = root
            root = self.root_model
            info.update(verdict='unsat' if root is None else 'sat', residual_work=meter.work-start,
                        lift_work=0, verify_work=0)
            if root is None or not witness:
                return info,None
            start = meter.work
            meter.reserve(2*self.n+8)
            meter.visit('place_indexed_terminals',2*self.n+3*len(root))
            model = [None]*self.n
            for v,c in zip(self.live,root):
                model[v] = c
            blocks.lift_into(model,(b.record for b in reversed(self.history)),meter)
            info['lift_work'] = meter.work-start
            start = meter.work
            meter.visit('verify_indexed_choices',4*self.n)
            meter.visit('verify_indexed_source_edges',7*len(self.source))
            if any(c not in DIGITS for c in model) or any(
                    mask & (1 << (3*model[u]+model[v])) for (u,v),mask in self.source.items()):
                raise AssertionError('invalid indexed source model')
            info['verify_work'] = meter.work-start
            return info,model
