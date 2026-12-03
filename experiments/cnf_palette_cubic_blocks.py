"""Recognize independent cubic triples up to a change of output on the upper parity plane."""
from dataclasses import dataclass

from . import cnf_palette_polynomial as anf


@dataclass(frozen=True)
class CubicBlocks:
    arity: int
    omitted: int
    quadratic: tuple
    triples: tuple

    @property
    def words(self):
        return 8 + (len(self.quadratic)+len(self.triples))*(1+(self.arity+63)//64)

    def nearest_quadratic(self, choices, meter):
        """Generate one nearest ANF. Each digit selects the exceptional point on one block."""
        if len(choices) != len(self.triples):
            raise ValueError('expected one three-bit choice per block')
        limbs = (self.arity+63)//64
        with anf.indexed.workspace(meter):
            size = len(self.quadratic)+7*len(self.triples)
            meter.reserve(size*(4+limbs)+20*limbs+18)
            terms = list(self.quadratic)
            for block,digit in zip(self.triples,choices):
                if not 0 <= digit < 8:
                    raise ValueError('block choices must be in 0..7')
                meter.visit('generate_nearest_local_quadratic', 64+40*limbs)
                bits = block
                ones = 0
                for j in range(3):
                    bit = bits & -bits
                    bits ^= bit
                    if digit & (1 << j):
                        ones |= bit
                # xyz XOR the selected point indicator cancels the top monomial.
                optional = block ^ ones
                subset = optional
                while subset:
                    subset = (subset-1) & optional
                    terms.append(ones | subset)
            return anf.cancel_terms(terms,limbs,meter)


def recover(law, meter):
    """Try every shore as the omitted parity coordinate. The stored output is tried first."""
    n = law.arity
    full = (1 << n)-1
    limbs = (n+63)//64
    for omitted in range(n-1,-1,-1):
        bit = 1 << omitted
        with anf.indexed.workspace(meter):
            meter.visit('try_cubic_output', 4+2*limbs)
            terms = law.terms if omitted == n-1 else law.restricted_terms(0,bit,full ^ bit,0,0,meter)
            meter.reserve((len(terms)+4)*(4+limbs)+12*limbs)
            used = 0
            triples = []
            quadratic = []
            for term in terms:
                meter.visit('recognize_cubic_blocks', 5+4*limbs)
                degree = term.bit_count()
                if degree < 3:
                    quadratic.append(term)
                elif degree == 3 and not used & term:
                    triples.append(term)
                    used |= term
                else:
                    break
            else:
                return CubicBlocks(n,omitted,tuple(quadratic),tuple(triples))
    return None
