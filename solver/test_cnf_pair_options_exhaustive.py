"""Cross-check every triangle-free permission matrix on four rows and three columns."""
from collections import Counter
from itertools import combinations, product
from unittest import TestCase

from experiments import cnf_pair_options as rule


class ExhaustivePairOptionTests(TestCase):
    def test_all_triangle_free_four_row_columns_with_signed_links(self):
        matrix = [[(-1)**(r+j) * (1+3*r+j) for j in range(3)] for r in range(4)]
        pairs = list(combinations(range(4),2))
        triangle_masks = [
            sum(1 << pairs.index(edge) for edge in combinations(triple,2))
            for triple in combinations(range(4),3)
        ]
        permitted = [mask for mask in range(64) if all(mask & tri != tri for tri in triangle_masks)]
        links = [((0,0),(1,3)), ((0,0),(2,2)), ((1,1),(2,3)), ((0,2),(1,0)),
                 ((2,0),(0,3)), ((2,1),(1,2)), ((1,3),(0,1)), ((0,0),(2,1))]
        fixed = matrix + [[-matrix[r][j],-matrix[s][k]] for (j,r),(k,s) in links]

        # Each of the 81 row placements asks for a particular set of pair permissions.
        needs = []
        for cols in product(range(3),repeat=4):
            if any(cols[r]==j and cols[s]==k for (j,r),(k,s) in links):
                continue
            needs.append(sum(1 << (6*cols[a]+i) for i,(a,b) in enumerate(pairs) if cols[a]==cols[b]))

        exclusions = {}
        for j in range(3):
            for mask in permitted:
                exclusions[j,mask] = [[-matrix[a][j],-matrix[b][j]] for i,(a,b) in enumerate(pairs)
                                      if not mask & (1 << i)]
        proof = dict(format=rule.FORMAT,matrix=matrix)
        counts = Counter()
        for x,y,z in product(permitted,repeat=3):
            available = x | (y << 6) | (z << 12)
            expected = any(required & ~available == 0 for required in needs)
            source = fixed + exclusions[0,x] + exclusions[1,y] + exclusions[2,z]
            verdict,placement = rule.classify(source,proof,rule.packed.Meter())
            self.assertEqual(verdict,'sat' if expected else 'unsat',(x,y,z))
            if expected:
                values = {v if placement[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
                self.assertTrue(all(any(v in values for v in clause) for clause in source))
            counts[verdict] += 1
        self.assertEqual(counts,{'sat':68569,'unsat':352})
