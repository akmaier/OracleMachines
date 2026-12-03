"""Bind a stream of named binary-clause edits to one recovered raw palette rectangle."""
from collections import Counter
from contextlib import contextmanager, nullcontext

from . import cnf_palette_block_index as indexed

frontier = indexed.frontier


def clause_key(x,y):
    return (x,y) if x<y else (y,x)


class RawBlockStream:
    def __init__(self,source,meter):
        # Immutable inputs can be borrowed like the input of the cold solver.
        # Mutable callers get an owned snapshot with its copy explicitly metered.
        meter.visit('check_snapshot_rows',len(source)+1)
        if not isinstance(source,tuple) or any(type(c) is not tuple for c in source):
            meter.visit('size_mutable_snapshot',len(source))
            words = 4+sum(4+len(c) for c in source)
            meter.reserve(words)
            meter.visit('freeze_raw_snapshot',words)
            source = tuple(tuple(c) for c in source)
        self.base = source
        with indexed.workspace(meter):
            matrix = frontier.coordinates(source,meter)
            lower,links = frontier.linked.relations(source,matrix,meter)
            rows,choices,graph,denied,star = frontier.project(lower,links,meter)
            del lower,links
        self.matrix,self.rows,self.choices,self.star = matrix,rows,choices,star
        meter.reserve(len(matrix)*(len(matrix[0])+4)+60*len(rows)+20)
        projection_scratch = 6*len(graph)+6*sum(map(len,graph))+6*len(denied)
        meter.reserve(projection_scratch)
        meter.visit('index_signed_choices',19*len(rows))
        self.address = {-matrix[r][col]:(v,c) for v,(pair,domain) in enumerate(zip(rows,choices))
                        for r in pair for c,col in enumerate(domain)}
        masks = {}
        for u,neighbors in enumerate(graph):
            for v in neighbors:
                if u<v:
                    meter.visit('encode_verified_raw_scope',35)
                    masks[u,v] = sum(1<<(3*c+d) for c,x in enumerate(choices[u])
                                     for d,y in enumerate(choices[v]) if (x,y) in denied)
        # Each pair of vertices permits 9 local pairs, each named by at most 4 literal pairs.
        meter.reserve((36*16+9*8)*len(masks))
        del graph,denied
        meter.release(projection_scratch)
        self.base_counts,self.support = Counter(),Counter()
        for row in source:
            meter.visit('bind_source_clause_multiplicity',4)
            if len(row)==2 and row[0] in self.address and row[1] in self.address:
                (u,c),(v,d) = (self.address[x] for x in row)
                if u!=v:
                    meter.visit('count_signed_alias',10)
                    self.base_counts[clause_key(*row)] += 1
                    edge = (u,c,v,d) if u<v else (v,d,u,c)
                    self.support[edge] += 1
        self.active = self.base_counts.copy()
        self.extra = set()
        self.index = indexed.BlockIndex(len(choices),masks,meter)

    def _bind(self,clause,add,revision,meter):
        """Resolve a signed delta under the caller's index lock."""
        meter.visit('bind_signed_clause_delta',26)
        if (type(add) is not bool or type(revision) is not int
                or revision!=self.index.revision or len(clause)!=2
                or any(type(x) is not int or x not in self.address for x in clause)):
            raise ValueError('unbound clause edit or stale revision')
        key = clause_key(*clause)
        (u,c),(v,d) = (self.address[x] for x in key)
        if u>v:
            u,c,v,d = v,d,u,c
        edge = (u,c,v,d)
        if (u,v) not in self.index.source or (not add and not self.active[key]):
            raise ValueError('missing clause or edit outside indexed scopes')
        delta = 1 if add else -1
        old = self.support[edge]
        return key,edge,delta,old,old+delta

    def edit(self,clause,add,revision,meter):
        with self.index.lock:
            key,edge,delta,old,new = self._bind(clause,add,revision,meter)
            if bool(old)!=bool(new):
                result = self.index.edit(edge,add,revision,meter)
            else:
                self.index.revision += 1
                result = dict(revision=self.index.revision,blocks_visited=0,training_hits=0,
                              root_changed=False,root_cached=self.index.root_model is not indexed.UNKNOWN)
            self._apply_counts(key,edge,delta,new)
            return result

    def _apply_counts(self,key,edge,delta,new):
        self.active[key] += delta
        self.support[edge] = new
        if key not in self.base_counts:
            if self.active[key]:
                self.extra.add(key)
            else:
                self.extra.discard(key)

    @contextmanager
    def trial(self,clause,add,revision,meter):
        """Bind one hypothetical edit, nesting safely even for duplicate clauses."""
        with self.index.lock, indexed.workspace(meter):
            key,edge,delta,old,new = self._bind(clause,add,revision,meter)
            meter.visit('save_and_restore_raw_trial',30)
            present = key in self.active
            supported = edge in self.support
            root = self.index.root_model
            original_token = self.index.trial_token
            change = (self.index.trial(edge,add,revision,meter)
                      if bool(old)!=bool(new) else nullcontext())
            with change:
                self._apply_counts(key,edge,delta,new)
                try:
                    self.index.revision = revision+1
                    self.index.trial_token = object()
                    yield
                finally:
                    self._apply_counts(key,edge,-delta,old)
                    if not present:
                        del self.active[key]
                    if not supported:
                        del self.support[edge]
                    self.index.root_model = root
                    self.index.revision = revision
                    self.index.trial_token = original_token

    @contextmanager
    def trial_many(self, edits, revision, meter):
        """Apply the final state of a sequence of signed deltas to the hierarchy once."""
        with self._batch_masks(edits,revision,meter) as masks:
            with self.index.trial_masks(masks,revision,meter) as info:
                yield info

    @contextmanager
    def _batch_masks(self, edits, revision, meter):
        """Bind ordered raw deltas, preserving their multiplicities for source checking."""
        with self.index.lock, indexed.workspace(meter):
            if type(revision) is not int or revision!=self.index.revision:
                raise ValueError('stale raw batch revision')
            masks = {}
            undo = []
            try:
                for clause,add in edits:
                    key,edge,delta,old,new = self._bind(clause,add,revision,meter)
                    meter.reserve(24)
                    meter.visit('save_and_restore_raw_batch_edit', 40)
                    undo.append((key,edge,delta,old,key in self.active,edge in self.support))
                    self._apply_counts(key,edge,delta,new)
                    if bool(old) != bool(new):
                        u,c,v,d = edge
                        scope = u,v
                        masks[scope] = masks.get(scope,self.index.source[scope]) ^ (1<<(3*c+d))
                yield masks
            finally:
                for key,edge,delta,old,present,supported in reversed(undo):
                    self._apply_counts(key,edge,-delta,old)
                    if not present:
                        del self.active[key]
                    if not supported:
                        del self.support[edge]

    def trial_answer(self,clause,add,revision,meter,*,witness=True):
        """Check a hypothetical raw edit, then discard its source changes and solver memo."""
        with self.trial(clause,add,revision,meter):
            info,placement = self.answer(meter,witness=witness)
            info.update(base_revision=revision,revision=revision+1)
            return info,placement

    def answer(self,meter,*,witness=True):
        with self.index.lock:
            result,digits = self.index.answer(meter,witness=witness)
            result['raw_witness_work'] = 0
            if digits is None:
                return result,None
            start = meter.work
            height,width = len(self.matrix),len(self.matrix[0])
            meter.visit('bind_indexed_placements',5*len(digits))
            groups = [self.star,*((self.choices[v][c],self.rows[v]) for v,c in enumerate(digits))]
            placement = frontier.linked.completion(height,width,groups,(),meter)
            meter.reserve(8*height*width)
            meter.visit('bind_lifted_assignment',5*height*width)
            true = {v if placement[r]==j else -v for r,row in enumerate(self.matrix)
                    for j,v in enumerate(row)}
            for clause in self.base:
                meter.visit('check_lifted_clause',2+len(clause))
                if not any(x in true for x in clause):
                    meter.visit('check_removed_clause',5)
                    if len(clause)==2:
                        key = clause_key(*clause)
                        if key in self.base_counts and not self.active[key]:
                            continue
                    raise AssertionError('indexed witness failed unchanged raw clause')
            for x,y in self.extra:
                meter.visit('check_added_clause',4)
                if x not in true and y not in true:
                    raise AssertionError('indexed witness failed added raw clause')
            result['raw_witness_work'] = meter.work-start
            return result,placement
