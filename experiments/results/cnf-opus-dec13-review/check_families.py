"""Check all endpoint restrictions on small chains and all assignments of small bicliques."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

from experiments import claude_y11_recursive_rule as chain

counts = Counter()
for width in (1, 2, 3):
    size = 2 ** width
    for length in (1, 2, 4):
        _, table = chain.rule(width, 1, [])
        for (v, w), possible in table.items():
            assert possible == (w in ((v + 1) % size, (v + 2) % size))
        # Enumerate all choice-bit strings for each prefix independently of the solver.
        levels = [{(j + sum(path)) % size for path in product((0, 1), repeat=j)} for j in range(length + 1)]
        for mask in range(1 << size):
            forbidden = {v for v in range(size) if mask >> v & 1}
            cnf, *_ = chain.build(width, length, forbidden)
            assert len(cnf) == width + length * 2 * size * width + len(forbidden)
            clause_truth, _ = chain.V89.cdcl(cnf, Counter())
            sat = bool(levels[-1] - forbidden)
            assert (clause_truth == 'SAT') == sat and clause_truth in ('SAT', 'UNSAT')
            if sat:
                generated, model = chain.glue_model(width, length, forbidden, levels, table)
                assert generated == cnf and all(any(model[abs(lit)] == (lit > 0) for lit in clause) for clause in cnf)
                counts['checked_models'] += 1
            else:
                generated, proof = chain.refutation(width, length, forbidden, levels)
                ok, why = chain.VC.check_rup(chain.VC.normalize([list(clause) for clause in cnf]), proof)
                assert generated == cnf and proof[-1] == [] and ok, why
                counts['checked_refutations'] += 1

for p, q in ((2, 2), (2, 3), (3, 3)):
    for assignment in product((False, True), repeat=p + q):
        left, right = assignment[:p], assignment[p:]
        factored = any(left) and any(right)
        edges = [(i, j) for i in range(p) for j in range(q)]
        check = lambda pairs: any(left[i] and right[j] for i, j in pairs)
        assert check(edges) == factored
        counts['biclique_assignments'] += 1
        if check(edges[1:]) != factored:
            assert sum(left) == sum(right) == 1 and left[0] and right[0]
            counts['deleted_edge_counterexamples'] += 1
out = Path(sys.argv[1])
out.write_text(json.dumps(dict(counts), indent=2, sort_keys=True) + '\n')
