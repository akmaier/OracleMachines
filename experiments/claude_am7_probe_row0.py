"""AM7 probe (written by Opus (Claude Opus 5.5) for todo.md task AM7): V89 on AK4's Q8 at 8 colours with symmetry-breaking units / predicates, 300 s CDCL cap. Run from the repository root with the scratchpad venv2's Python."""
import sys, time; sys.path.insert(0,'.'); from collections import Counter
import experiments.claude_ak4_queens_colouring as Q, experiments.claude_ah4_mycielski as AH4, experiments.claude_v89_fast_cdcl as V89, experiments.claude_v93_cdcl_slice as V93
n=k=8; V,E=Q.queens(n); cnf=AH4.colouring(V,E,k)
x=lambda v,a: v*k+a+1
row0=[(x(c,c),) for c in range(k)]
# column 0 (cells (r,0) = r*n) is also an 8-clique; with row 0 fixed, cell (1,0) cannot take colours 0 (same column as (0,0)) or 1 ((0,1) adjacent diag/row?) -- extra: lex on column 0's colours is not justified; probe only row0
for label, F in (('row0', cnf+row0),):
    t=time.process_time()
    try: r=V93.run_slice(lambda: V89.cdcl([list(c) for c in F], Counter())[0], 300)
    except V93.Slice: r=None
    print(label, r or 'timeout', round(time.process_time()-t,1), flush=True)
