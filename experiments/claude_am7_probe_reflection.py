"""AM7 probe (written by Opus (Claude Opus 5.5) for todo.md task AM7): V89 on AK4's Q8 at 8 colours with symmetry-breaking units / predicates, 300 s CDCL cap. Run from the repository root with the scratchpad venv2's Python."""
import sys, time; sys.path.insert(0,'.'); from collections import Counter
import experiments.claude_ak4_queens_colouring as Q, experiments.claude_ah4_mycielski as AH4, experiments.claude_v89_fast_cdcl as V89, experiments.claude_v93_cdcl_slice as V93
n=k=8; V,E=Q.queens(n); cnf=AH4.colouring(V,E,k)
x=lambda v,a: v*k+a+1
row0=[(x(c,c),) for c in range(k)]
top=max(abs(l) for c in cnf for l in c)
order=[x(r*n+c, a) for r in range(1, n) for c in range(n) for a in range(k)]
sig=lambda var: (lambda v,a: x((v//n)*n + (n-1-(v%n)), k-1-a))((var-1)//k, (var-1)%k)
sbp=[]; e_prev=None
for X in order:
    Y=sig(X)
    if X==Y: continue
    sbp.append(tuple(([-e_prev] if e_prev else []) + [-X, Y]))
    top+=1; e=top
    conds=[e_prev] if e_prev else []
    sbp += [(-e, c) for c in conds] + [(-e, -X, Y), (-e, X, -Y)]
    sbp.append(tuple([e]+[-c for c in conds]+[X, Y])); sbp.append(tuple([e]+[-c for c in conds]+[-X, -Y]))
    e_prev=e
t=time.process_time()
try: r=V93.run_slice(lambda: V89.cdcl([list(c) for c in cnf+row0+sbp], Counter())[0], 300)
except V93.Slice: r=None
print('row0+vertical_reflection_colour_reversal', r or 'timeout', round(time.process_time()-t,1), flush=True)
