"""Measure the binary cut ranks of a coupling on a supplied tree of disjoint blocks."""
from . import cnf_palette_cubic_core as core


def inspect_tree(neighbors, block_masks, tree, meter):
    """Integer leaves index block masks. A pair joins two subtrees."""
    size = len(neighbors)
    whole = (1<<size)-1
    limbs = (size+63)//64
    with core.anf.indexed.workspace(meter):
        meter.reserve((size+len(block_masks)+8)*(8+4*limbs))
        union = 0
        for mask in block_masks:
            if mask<=0 or mask & ~whole or mask & union:
                raise ValueError('blocks must be nonempty and disjoint')
            union |= mask
        if union!=whole:
            raise ValueError('blocks must cover the input')
        for i,row in enumerate(neighbors):
            if row<0 or row & ~whole or row & (1<<i):
                raise ValueError('invalid quadratic adjacency row')
            meter.visit('validate_cross_matrix',4+row.bit_count()*(4+limbs))
            if any(not neighbors[bit.bit_length()-1] & (1<<i) for bit in core.set_bits(row)):
                raise ValueError('asymmetric quadratic adjacency')

        seen = set()
        ranks = []
        # Postorder without Python recursion on long chains.
        todo = [(tree,False)]
        stack = []
        while todo:
            node,join = todo.pop()
            meter.visit('inspect_cut_tree',8+limbs)
            if isinstance(node,int):
                if node in seen or not 0<=node<len(block_masks):
                    raise ValueError('invalid or repeated block index')
                seen.add(node)
                mask,depth = block_masks[node],0
            elif join:
                a,da = stack.pop()
                b,db = stack.pop()
                mask,depth = a|b,max(da,db)+1
            else:
                if not isinstance(node,(tuple,list)) or len(node)!=2:
                    raise ValueError('expected a binary tree')
                todo.extend(((node,True),(node[1],False),(node[0],False)))
                continue
            basis = {}
            outer = whole ^ mask
            for bit in core.set_bits(mask):
                core.insert_row(basis,neighbors[bit.bit_length()-1] & outer,meter,limbs)
            meter.visit('compute_boundary_rank',mask.bit_count()*(5+limbs))
            ranks.append(len(basis))
            stack.append((mask,depth))
        if seen!=set(range(len(block_masks))):
            raise ValueError('tree omitted a block')
        width = max(ranks)
        return dict(width=width,depth=depth,nodes=len(ranks),max_interface_labels=1<<width,
                    certified=width<=3)
