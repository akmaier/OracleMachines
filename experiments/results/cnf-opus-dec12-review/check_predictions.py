from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys
import z3
from experiments.claude_x19_hwb_residuals import hwb_residual

work=Path(sys.argv[1]);rows=[]
for b in (8,10,12):
    cnf=hwb_residual(b)
    vs={abs(l):z3.Bool(f"x{abs(l)}") for c in cnf for l in c}
    solver=z3.Solver();solver.add([z3.Or([vs[l] if l>0 else z3.Not(vs[-l]) for l in c]) for c in cnf])
    sat=unsat=0
    for bits in product([0,1],repeat=b):
        assumed=[vs[i] if bit else z3.Not(vs[i]) for i,bit in enumerate(bits,1)]
        result=solver.check(*assumed)
        expected=bool(sum(bits) and bits[sum(bits)-1])
        assert result==(z3.sat if expected else z3.unsat)
        sat+=expected;unsat+=not expected
    rows.append(dict(width=b,clauses=len(cnf),sat=sat,unsat=unsat))
lower=[]
for r in json.loads((work/"x102/sources.json").read_bytes()):
    if r["seed"] is not None:continue
    raw=(work/"x102/src"/(r["id"]+".cnf")).read_bytes()
    assert sha256(raw).hexdigest()==r['sha256']
    first=[abs(int(l)) for l in raw.splitlines()[1].split()[:-1]]
    assert len(set(first))==len(first)==r['n']
    lower.append(dict(id=r['id'],source_sha256=r['sha256'],clique=len(first),triangle=first[:3]))
(work/'predictions.json').write_text(json.dumps(dict(hwb=rows,primal_graph=lower),indent=1)+'\n')
