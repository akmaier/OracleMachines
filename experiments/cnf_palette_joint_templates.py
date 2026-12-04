"""Recover rotation recipes and their exact collision space over every primary factor."""
from . import cnf_palette_cyclic_minor as minor
from . import cnf_palette_cyclic_profiles as cyclic


class PrimaryRecipes:
    """Triangularize the observed orbit rows by invertible operations on recipe columns."""

    def __init__(self, templates, keys, factor, multiplicity):
        degree = factor.bit_length()-1
        self.modulus = sum(1 << (i*multiplicity) for i in range(degree+1) if factor & (1<<i))
        self.factor = factor
        self.steps = []
        self.products = 0
        count = len(templates)
        # Each column carries its transform in the original recipe coordinates.
        columns = [[cyclic.remainder(t.get(key,0),self.modulus) for key in keys]
                   + [int(i==j) for j in range(count)] for i,t in enumerate(templates)]
        for pivot in range(count):
            best = None
            for j in range(pivot,count):
                for i in range(len(keys)):
                    value = columns[j][i]
                    if value:
                        divisor = 1 if multiplicity==1 else cyclic.gcd(value,self.modulus)
                        if best is None or divisor.bit_length()<best[0].bit_length():
                            best = (divisor,i,j)
                        if divisor==1:
                            break
                if best is not None and best[0]==1:
                    break
            if best is None:
                break
            # Ideals in F2[z]/(f^e) form a chain. This smallest valuation
            # divides every remaining entry, including the whole pivot column.
            divisor,row,j = best
            columns[pivot],columns[j] = columns[j],columns[pivot]
            col = columns[pivot]
            inverse = cyclic.inverse(cyclic.quotient(col[row],divisor),self.modulus)
            columns[pivot] = col = [self._multiply(v,inverse) for v in col]
            for j in range(pivot+1,count):
                scale = cyclic.quotient(columns[j][row],divisor)
                if scale:
                    columns[j] = [v ^ self._multiply(w,scale) for v,w in zip(columns[j],col)]
            # Later pivots leave this original row zero to the right.
            previous = tuple(columns[j][row] for j in range(pivot))
            bits = self.modulus.bit_length()-divisor.bit_length()
            self.steps.append((keys[row],previous,divisor,bits))
        chosen = {key for key,_,_,_ in self.steps}
        self.checks = [(key,tuple(columns[j][i] for j in range(len(self.steps))))
                       for i,key in enumerate(keys) if key not in chosen]
        self.tags = [tuple(col[len(keys):]) for col in columns]
        self.image_bits = sum(bits for _,_,_,bits in self.steps)

    def _multiply(self,a,b):
        self.products += 1
        return minor.multiply(a,b,self.modulus)

    def coordinates(self,target):
        """Read the pivot rows and take the unique reduced quotient at each pivot."""
        coordinates = []
        state = 0
        offset = 0
        for key,previous,divisor,bits in self.steps:
            value = cyclic.remainder(target.get(key,0),self.modulus)
            for c,w in zip(previous,coordinates,strict=True):
                value ^= minor.multiply(c,w,self.modulus)
            if cyclic.remainder(value,divisor):
                return None
            word = cyclic.quotient(value,divisor)
            state |= word << offset
            offset += bits
            coordinates.append(word)
        for key,row in self.checks:
            value = cyclic.remainder(target.get(key,0),self.modulus)
            for c,w in zip(row,coordinates,strict=True):
                value ^= minor.multiply(c,w,self.modulus)
            if value:
                return None
        return state

    def unpack(self,state):
        for _,_,_,bits in self.steps:
            yield state & ((1<<bits)-1)
            state >>= bits

    def weights(self,state):
        weights = [0]*len(self.tags)
        for tag,value in zip(self.tags,self.unpack(state)):
            for i,t in enumerate(tag):
                if t and value:
                    weights[i] ^= minor.multiply(t,value,self.modulus)
        return weights

    def collisions(self):
        for j,tag in enumerate(self.tags):
            divisor = self.steps[j][2] if j<len(self.steps) else self.modulus
            if divisor!=1:
                multiplier = cyclic.quotient(self.modulus,divisor)
                yield [minor.multiply(v,multiplier,self.modulus) for v in tag],divisor.bit_length()-1


class JointRecipes:
    def __init__(self,period,templates):
        self.modulus = (1<<period)|1
        self.count = len(templates)
        keys = list(dict.fromkeys(k for t in templates for k in t))
        self.keys = frozenset(keys)
        self.components = [(cyclic.primary_projector(period,f),PrimaryRecipes(templates,keys,f,period & -period))
                           for f in cyclic.rotation_factors(period)]
        self.image_bits = sum(part.image_bits for _,part in self.components)

    def coordinates(self,target):
        if any(v and k not in self.keys for k,v in target.items()):
            return None
        state = offset = 0
        for _,part in self.components:
            reduced = part.coordinates(target)
            if reduced is None:
                return None
            state |= reduced << offset
            offset += part.image_bits
        return state

    def weights(self,state):
        weights = [0]*self.count
        for projector,part in self.components:
            local = part.weights(state & ((1<<part.image_bits)-1))
            state >>= part.image_bits
            for j,v in enumerate(local):
                weights[j] ^= minor.multiply(projector,v,self.modulus)
        return weights

    def generator_recipes(self):
        count = max(len(part.steps) for _,part in self.components)
        recipes = [[0]*self.count for _ in range(count)]
        for projector,part in self.components:
            for j in range(len(part.steps)):
                for i,v in enumerate(part.tags[j]):
                    recipes[j][i] ^= minor.multiply(projector,v,self.modulus)
        return recipes

    def generator_weights(self,state):
        values = [0]*max(len(part.steps) for _,part in self.components)
        for projector,part in self.components:
            for j,v in enumerate(part.unpack(state)):
                values[j] ^= minor.multiply(projector,v,self.modulus)
            state >>= part.image_bits
        return values

    def collisions(self):
        for projector,part in self.components:
            for tag,bits in part.collisions():
                yield [minor.multiply(projector,v,self.modulus) for v in tag],bits
