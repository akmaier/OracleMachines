"""Recover a single tile edit and compile the actual word through its intact siblings."""
from collections import Counter
from dataclasses import dataclass

from .cnf_cubic_cross_components import _nonzero
from .cnf_cubic_tile_substitutions import Nesting, lift_trace, recover_nesting
from .cnf_cubic_tile_algebra import open_channels


@dataclass(frozen=True)
class TileRepair:
    position: int
    nesting: Nesting


def _broken_pair(letters, offset, work):
    """Find the sole equal pair in this cyclic frame."""
    broken = None
    for i in range(offset, len(letters), 2):
        work.charge(3)
        if letters[i] == letters[(i+1) % len(letters)]:
            if broken is not None:
                return None
            broken = i
    return broken


def first_pair_edit(letters, work):
    """Any valid frame suffices to count the observed word with one marked pair."""
    work.charge(2)
    if not letters or len(letters) % 2:
        return None
    for offset in (0, 1):
        broken = _broken_pair(letters,offset,work)
        if broken is not None:
            work.charge(4+len(letters)//2)
            return TileRepair((broken+1) % len(letters), Nesting(letters[offset::2], (offset,)))
    return None


def recover_tile_edits(letters, work):
    """Return each one-flip neighbor with a substitution level and its maximum depth."""
    n = len(letters)
    work.charge(2)
    if not n or n % 2:
        return []
    positions = set()
    for offset in (0, 1):
        broken = _broken_pair(letters,offset,work)
        if broken is not None:
            work.charge(3)
            positions.update((broken, (broken+1) % n))

    repairs = []
    for i in sorted(positions):
        work.charge(3*n+5)
        candidate = letters[:i] + (1-letters[i],) + letters[i+1:]
        repairs.append(TileRepair(i, recover_nesting(candidate, work)))
    return repairs


# Child words for the parent basis I, A'=AB, B'=BA, A'B'=ABBA.
CHILD_BASIS = ((), (0,1), (1,0), (0,1,1,0))
BASIS_LENGTH = (0,1,1,2)


def _coordinates(word, work):
    channels, peak = open_channels(word, work)
    unpacking = 2*sum(map(len,channels))
    work.charge(unpacking)
    return tuple({divmod(key,len(word)+1):v for key,v in row.items()} for row in channels), max(peak,unpacking)


def _join_terms(out, poly, stencil, work):
    for (di,dj), factor in stencil.items():
        work.charge(1+5*len(poly))
        for (i,j), value in poly.items():
            out[i+di,j+dj] += factor*value


def _lift(terms, length, work):
    work.charge(2)
    if len(terms) == 1:
        ((i,j), value), = terms.items()
        if j == 0:
            work.charge(3)
            return {(2*i,length-2*i):value}, 2
    return lift_trace(terms,length,work)


def marked_trace(repair, work):
    """Start beyond the damaged root block and descend with one open four-channel product."""
    root, offsets = repair.nesting.root, repair.nesting.offsets
    depth = len(offsets)
    work.charge(2*depth+2*len(root)+8)
    start = sum(offset << j for j,offset in enumerate(offsets))
    block, local = divmod((repair.position-start) % (len(root) << depth), 1 << depth)
    letter = root[block]
    remainder = root[block+1:] + root[:block]
    # Swapping the two equally traced generators preserves the closed answer.
    # Start with A so an initial unlike pair uses the basis element AB directly.
    work.charge(1)
    if remainder and remainder[0]:
        work.charge(2*len(remainder)+1)
        letter ^= 1
        remainder = tuple(v ^ 1 for v in remainder)
    channels, peak = _coordinates(remainder, work)
    length = len(remainder)
    kernels = {}
    kernel_slots = 0
    for level in reversed(range(1,depth)):
        side = (local >> level) & 1
        sibling = 1 ^ letter ^ side
        letter ^= side
        out = [Counter() for _ in channels]
        work.charge(9)
        old_slots = sum(map(len,channels))
        for basis, terms in enumerate(channels):
            if not terms:
                continue
            lifted, lift_peak = _lift(terms, length-BASIS_LENGTH[basis], work)
            child = CHILD_BASIS[basis]
            word = child+(sibling,) if side else (sibling,)+child
            work.charge(2+len(word))
            if word not in kernels:
                kernels[word], setup_peak = _coordinates(word, work)
                peak = max(peak,old_slots+kernel_slots+sum(map(len,out))+len(lifted)+setup_peak)
                kernel_slots += sum(map(len,kernels[word]))
            peak = max(peak,old_slots+kernel_slots+sum(map(len,out))+lift_peak)
            for dest, stencil in zip(out,kernels[word]):
                _join_terms(dest,lifted,stencil,work)
            peak = max(peak,old_slots+kernel_slots+sum(map(len,out))+len(lifted))
        peak = max(peak,old_slots+kernel_slots+2*sum(map(len,out)))
        channels = tuple(_nonzero(row,work) for row in out)
        length = 2*length+1

    # The damaged pair is two copies of its intact sibling. Close directly on
    # that square times each of I, AB, BA, ABBA, in the original microtile seeds.
    doubled = 1 ^ letter ^ (local & 1)
    mixed = {(0,1):1, (1,1):-1, (1,0):-1}
    last = ({(0,1):1,(1,0):-2,(2,0):5,(1,1):-2,(3,0):-2} if doubled == 0 else
            {(0,2):1,(1,1):-2,(2,0):1,(3,0):-2})
    final = ({(0,0):1,(1,0):-2}, mixed, mixed, last)
    result = Counter()
    for basis, (row, stencil) in enumerate(zip(channels,final)):
        if row:
            lifted, lift_peak = _lift(row, length-BASIS_LENGTH[basis], work)
            _join_terms(result,lifted,stencil,work)
            peak = max(peak,kernel_slots+sum(map(len,channels))+2*len(result)+lift_peak)
    return _nonzero(result,work), peak
