"""Orient one two-pair high seed and lift dependent middle columns over GF(64)."""
from . import cnf_palette_cubic_six_selector_field as six


def combine(columns, bits):
    value = 0
    for bit in six.core.set_bits(bits):
        value ^= columns[bit.bit_length()-1]
    return value


def pack(entries):
    return sum(c << (6*i) for i,c in enumerate(entries))


class SeedGeometry:
    """Four packed coefficients in the physical hyperbolic basis."""

    def __init__(self,tables,meter):
        self.tables = tables
        self.logs,self.powers,self.trace = tables
        self.meter = meter
        # A = [[0,1],[1,a]] has determinant one and no eigenline over K.
        self.a = self.inverse(self.trace.index(1))
        meter.reserve(2700)
        meter.visit('prepare_cubic_seed_rotations',64*8)

    def mul(self,a,b):
        return self.powers[(self.logs[a]+self.logs[b])%63] if a and b else 0

    def inverse(self,c):
        return self.powers[-self.logs[c]%63]

    def scale(self,v,c):
        return pack(self.mul((v >> (6*i)) & 63,c) for i in range(4))

    def polar(self,v,w):
        value = 0
        for i in range(4):
            value ^= self.mul((v >> (6*i)) & 63,(w >> (6*(i^1))) & 63)
        return value

    def norm(self,v):
        return self.mul(v & 63,(v >> 6) & 63)^self.mul((v >> 12) & 63,v >> 18)

    def eliminate(self,v,pivot):
        """Clear the last occupied coordinate of a nonzero field pivot."""
        index = 6*((pivot.bit_length()-1)//6)
        c = self.mul((v >> index) & 63,self.inverse(pivot >> index))
        return v^self.scale(pivot,c)

    def rotation(self,v,operation):
        # Represent the physical product as det [[x,y],[z,t]] = xt+yz.
        x,t,y,z = ((v >> (6*i)) & 63 for i in range(4))
        if operation in ('right A','both A'):
            x,y,z,t = y,x^self.mul(self.a,y),t,z^self.mul(self.a,t)
        if operation in ('left A','both A'):
            x,y,z,t = z,t,x^self.mul(self.a,z),y^self.mul(self.a,t)
        elif operation=='add upper row':
            z,t = z^x,t^y
        elif operation=='add lower row':
            x,y = x^z,y^t
        return pack((x,t,y,z))

    def candidates(self,v):
        if self.norm(v):
            return ('identity','left A','add upper row','add lower row')
        return ('identity','left A','right A','both A')

    def orient(self,seed,d10,d18,d34):
        eta,z = pack(d18),pack(d34)
        pivot = next(i for i,c in enumerate(d18) if c)
        mu = self.mul(d10[pivot],self.inverse(d18[pivot]))
        zbar = self.eliminate(z,eta)
        cols = list(seed.slope_basis)
        values = [0]
        for col in cols:
            values += [v^col for v in values]
        combined = 0
        for t,v in enumerate(values[1:],1):
            lt = self.logs[t]
            factor = self.powers[-8*lt%63]^self.mul(mu,self.powers[-16*lt%63])
            combined ^= self.scale(v,factor)
        self.meter.visit('read_cubic_high_seed',64*164)
        if not combined and not zbar:
            # Zero polar coefficient at orbit 23 leaves at most one clean pair.
            if seed.pairs>1:
                raise AssertionError('zero combined vector consumed the spare pair')
            combined = 1 << (12*seed.pairs)
            cols = [c^self.scale(combined,self.powers[8*j%63]) for j,c in enumerate(cols)]
            self.meter.visit('add_spare_high_axis',6*100)
        for operation in self.candidates(combined):
            w = self.rotation(combined,operation)
            self.meter.visit('test_cubic_seed_rotation',480)
            if zbar:
                wbar = self.eliminate(w,eta)
                good = not wbar or self.eliminate(wbar,zbar)!=0
            else:
                good = self.polar(w,eta)!=0
            if good:
                self.meter.visit('apply_cubic_seed_rotation',6*148)
                return [self.rotation(c,operation) for c in cols],w
        raise AssertionError('the high-seed orbit failed to span four field coordinates')

    def joint_plane(self,eta,w):
        """Project the coordinate basis onto the orthogonal complement of a nondegenerate pair."""
        inv = self.inverse(self.polar(eta,w))
        projected = []
        for i in range(4):
            v = 1 << (6*i)
            v ^= self.scale(eta,self.mul(self.polar(v,w),inv)) ^ self.scale(w,self.mul(self.polar(v,eta),inv))
            projected.append(v)
        p,q = next((p,q) for i,p in enumerate(projected) for q in projected[:i] if self.polar(p,q))
        self.meter.visit('construct_joint_field_plane',1800)
        return p,self.scale(q,self.inverse(self.polar(p,q)))

    def finish(self,before,points,low,high,h,plane_column,w,column_basis,complete_quotient,*,expected_rank=8):
        """Fit short syndrome and the middle quotient, then the remaining h bits."""
        meter = self.meter
        H = [sum(self.trace[self.powers[(j+7*self.logs[t])%63]] << t for t in range(1,64))
             for j in range(6)]
        meter.visit('build_rotated_orbit_seven',6*64*24)
        low_rows = column_basis(low,meter,allow_quadratic=True)
        augmented = column_basis(low+H,meter,allow_quadratic=True) if h else low_rows
        def project(word,rows):
            return six.reduce_word(word,rows,meter)[0]
        rows,kernel = {},[]
        for i,col in enumerate(high):
            remainder,used = six.reduce_word(project(col,augmented),rows,meter)
            tag = used^(1 << i)
            if remainder:
                rows[remainder.bit_length()-1] = remainder,tag
            else:
                kernel.append(tag)
        rest,v = six.reduce_word(project(before,augmented),rows,meter)
        if rest or len(rows)!=expected_rank:
            raise AssertionError('rotation failed to span the short and middle coefficients')

        def residual(v):
            meter.visit('evaluate_rotated_slope',420)
            return before^combine(high,v)^combine(H,self.norm(v))
        after = residual(v)
        if h==1 and project(after,low_rows):
            # The affine kernel has dimension at least 16, exceeding the maximal isotropic
            # dimension (12) of the nondegenerate missing-bit polar form.
            for k in kernel:
                if not project(residual(v^k),low_rows):
                    v ^= k
                    break
            else:
                projected_H = [project(c,low_rows) for c in H]
                for i,k in enumerate(kernel):
                    for l in kernel[:i]:
                        meter.visit('test_cubic_binary_polar',160)
                        if combine(projected_H,self.polar(k,l)):
                            v ^= k^l
                            break
                    else:
                        continue
                    break
                else:
                    raise AssertionError('oversized binary kernel was isotropic')
            after = residual(v)
        powers4 = [self.scale(v,self.powers[4*j%63]) for j in range(6)]
        if h==6:
            moved = [point^self.scale(v,self.powers[4*self.logs[t]%63]) if t else point
                     for t,point in enumerate(points)]
            meter.visit('translate_joint_plane_origin',64*102)
            extra,chosen = complete_quotient(after,moved,low,6,plane_column,self.tables,meter,
                                             plane=self.joint_plane(pack(plane_column),w))
            powers4 = [a^b for a,b in zip(powers4,extra)]
        else:
            rest,chosen = six.reduce_word(after,low_rows,meter)
            if rest:
                raise AssertionError('low slopes missed the selected cubic target')
        meter.visit('decode_rotated_row_witness',6*220)
        return [col^self.scale(chosen,self.powers[2*j%63]) for j,col in enumerate(powers4)]
