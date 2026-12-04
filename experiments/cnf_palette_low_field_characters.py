"""Count obstructions to lifting mixed slopes after freeing both low powers."""
from fractions import Fraction

from . import cnf_palette_cubic_six_selector_field as six


def binary_rank(columns):
    rows = {}
    for column in columns:
        while column:
            pivot = column.bit_length()-1
            if pivot not in rows:
                rows[pivot] = column
                break
            column ^= rows[pivot]
    return len(rows)


def certificate(base,slots,tables,meter,*,syndrome_rank=5,classify_support=False,include_rotation=False,include_trace=False):
    """Return rank counts for quadratic data on the selected pairs, or None outside the promise."""
    logs,powers,_ = tables
    axes = [side for slot in slots for side in (slot,slot^1)]
    values = [sum(((point >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes)) for point in base]
    anf = list(values)
    for j in range(6):
        for t in range(64):
            if t & (1 << j):
                anf[t] ^= anf[t^(1 << j)]
    meter.visit('check_field_fiber_degree',64*(18+12*len(axes)))
    if anf[0] or any(v and m.bit_count()>2 for m,v in enumerate(anf)):
        return None
    exponents = (6,10,12,18,20,24,34,36,40,48)
    data = {}
    for e in exponents:
        row = []
        for i in range(len(axes)):
            coeff = 0
            for t,point in enumerate(values[1:],1):
                value = (point >> (6*i)) & 63
                if value:
                    coeff ^= powers[(logs[value]-e*logs[t])%63]
            row.append(coeff)
        data[e] = row
    meter.visit('read_low_field_moments',len(exponents)*len(axes)*64*24)

    def columns(terms,scalars):
        result = []
        for v in scalars:
            word = 0
            for e,power in terms:
                for i,c in enumerate(data[e]):
                    if c:
                        word ^= powers[(logs[c]+power*logs[v])%63] << (6*i)
            result.append(word)
        return result
    # Each tuple is a field exponent and the Frobenius power of its moment.
    field = (1,2,4,8,16,32)
    four = (1,powers[21])
    eight = (1,powers[9],powers[18])
    x = columns(((6,1),(34,32),(48,16)),field)
    y = columns(((10,1),(24,8),(36,32)),field)
    z = columns(((12,4),(18,1),(40,32)),field)
    u = columns(((20,1),),four)
    rank_u = binary_rank(u)
    rank_zero = binary_rank(y+z+u)
    rank = binary_rank(x+y+z+u)
    tuples = 1 << (20-rank)
    zero_x = 1 << (14-rank_zero)
    zero_xyz = 1 << (2-rank_u)
    # Rank-one characters with first core coordinate zero must also kill
    # the t^4 slope on every side, since that coordinate of their image vanishes.
    second_x = columns(((12,1),(36,32),(48,16)),field)
    second_y = columns(((20,1),(40,32)),field)
    restricted = columns(((24,1),),eight)
    if not rank_u:
        restricted += columns(((18,1),),four)
    rank_one = 8*(tuples-zero_x) + 64**2*8*zero_xyz
    def compatible_one(mask):
        def rank_on(columns):
            return binary_rank(c & mask for c in columns)
        second_zero = 1 << (11-rank_u-rank_on(second_y+restricted))
        second = 1 << (17-rank_u-rank_on(second_x+second_y+restricted))
        both_zero = 1 << (5-rank_u-rank_on(restricted))
        return 8*(tuples-zero_x) + second-second_zero + 64*both_zero
    left = sum(63 << (12*i) for i in range(len(slots)))
    right = left << 6
    # A missing fixed-span character must annihilate the t^4 columns on
    # the side opposite the free slopes. Joint Fourier bias requires both.
    def fixed_options():
        for flips in range(1 << len(slots)):
            mask = sum(63 << (12*i+(0 if (flips >> i)&1 else 6)) for i in range(len(slots)))
            yield compatible_one(mask),flips
    fixed_one,flips = min(fixed_options())
    strong_one = compatible_one(left|right)
    rank_two = 8*(64**2*tuples+(64**3-1-64**2)*zero_xyz)
    half = 8*64**3*tuples
    counts = (8*zero_xyz,rank_one,rank_two,half-rank_one,half-rank_two-8*zero_xyz)
    def bound(one):
        total = sum(Fraction(c,64**(len(slots)*k)) for k,c in enumerate((0,one,*counts[2:])) if k)
        return total/(1 << (5-syndrome_rank))
    meter.visit('rank_low_field_moments',8000+144*len(axes)*32+2400*(1 << len(slots)))
    profile = {}
    if classify_support:
        support = tuple(e for e,row in data.items() if any(row))
        # Field independence of four columns is equivalent to binary
        # independence of their 24 products by a polynomial basis.
        independent = False
        if len(support)==4:
            multiples = [col for e in support for col in columns(((e,1),),field)]
            independent = binary_rank(multiples)==24
            meter.visit('classify_four_field_columns',24*(6*len(axes)+24*16))
        profile = dict(intrinsic_support=support,four_independent=independent,exponent_18_column=tuple(data[18]))
        if include_rotation and set(support)<={6,10,18,34} and rank_zero==6 and any(data[18]):
            profile['rotation_columns'] = (tuple(data[10]),tuple(data[18]),tuple(data[34]))
            meter.visit('select_dependent_middle_columns',80)
        if include_trace and set(support)<={6,10,34} and any(data[10]):
            profile['trace_columns'] = (tuple(data[6]),tuple(data[10]))
            meter.visit('select_trace_seed_columns',64)
    return dict(**profile,cubic_rank=rank,rank_without_diagonal=rank_zero,subfield_rank=rank_u,
                counts=counts,compatible_rank_one_upper=strong_one,fixed_rank_one_upper=fixed_one,slot_flips=flips,
                fixed_failure_bound=bound(fixed_one),joint_bias_bound=bound(strong_one))
