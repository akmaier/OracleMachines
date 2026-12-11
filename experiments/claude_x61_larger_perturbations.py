"""X61: forced and near-closed holes at larger n (SAT witness, after X53).

X53's taxonomy of perturbed holes (symmetric / near-closed / forced) came
from n <= 64. Here: one-literal perturbations (X24's procedure, seed 61061)
of X6's adder and mto siblings (capacity K = 2, m = 2n pigeons) at
n = 96 and 128, 20 per (family, n).
Per instance:
  class   on the perturbed hole's component (X45's extraction): 'forced' if
          the empty occupying set is infeasible and no single pigeon fits;
          otherwise the share of 40 seeded random pairs that are feasible
          (all -> 'symmetric', some -> 'near-closed', none -> 'closed-pairs')
  x53     X53's worker cold (RLIMIT_CPU 10 s): seed mode 'pair', and, if it
          finds nothing, seed mode 'any' in a second cold process (as X53's
          'pair then any' sequence, here with a full 10 s each)
  cdcl    for instances neither mode solves: V89 CDCL, 600 s slice
Models are checked by verifier/verify_model.py.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x61_larger_perturbations
Written by Opus (Claude Opus 5.5) for todo.md task X61.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

OUT = Path('experiments/results/x61-larger-perturbations')


def instances():
    import experiments.claude_x6_sat_siblings as X6
    rng = random.Random(61061)
    out = []
    for fam in ('adder', 'mto'):
        for n in (96, 128):
            raw = X6.sibling(fam, n)
            pig = X6.K * n
            for p in range(20):
                pert = list(raw)
                i = rng.randrange(pig, len(pert))
                c = list(pert[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                pert[i] = tuple(c)
                out.append((fam, n, p, i, [tuple(c) for c in raw], pert))
    return out


def classify(cnf, idx):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x6_sat_siblings as X6
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    rest = [c for c in cnf if tuple(c) not in famset]
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    h = find(abs(cnf[idx][0]))
    comp = [c for c in rest if find(abs(c[0])) == h]
    occ = [l for c in fam for l in c if find(abs(l)) == h]
    feas = lambda S: X6.cdcl(comp + [(l,) if l in S else (-l,) for l in occ])[0] == 'SAT'
    rng = random.Random(61)
    empty = feas(set())
    singles = sum(feas({l}) for l in rng.sample(occ, 10))
    pairs = sum(feas(set(rng.sample(occ, 2))) for _ in range(40))
    st, m = X6.cdcl(comp)
    free = sum(m.get(abs(l), False) == (l > 0) for l in occ) if st == 'SAT' else None
    if not empty and not singles and not pairs:
        c = 'forced'
    elif pairs == 40:
        c = 'symmetric'
    elif pairs:
        c = 'near-closed'
    else:
        c = 'closed-pairs'
    return dict(cls=c, empty_feasible=empty, singles_of_10=singles, pairs_of_40=pairs, free_model_occupancy=free, hole_lits=len(occ))


def x53(path, d, mode):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x53_pair_first_revise', 'one', str(path), str(d), mode],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(answer=None, result='timeout' if pr.returncode in (-24, -9) else 'error')


def cdcl(path, d):
    code = ('import sys, json, hashlib; from collections import Counter; from pathlib import Path\n'
            'sys.path.insert(0, "verifier"); import verify_model as VM\n'
            'import experiments.claude_v89_fast_cdcl as V89, experiments.claude_v93_cdcl_slice as V93\n'
            'raw = Path(sys.argv[1]).read_bytes(); cnf = [tuple(c) for c in VM.read_dimacs(raw)]\n'
            'try:\n    r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 600.0)\nexcept Exception:\n    r = None\n'
            'out = dict(answer=r[0] if r else "budget")\n'
            'if r and r[0] == "SAT":\n'
            '    p = Path(sys.argv[2]) / (Path(sys.argv[1]).stem + ".cdcl.model.json")\n'
            '    p.write_text(json.dumps(dict(format="oracle-model-1", cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in r[1].items() if b))))\n'
            '    out["checked"] = VM.verify(p)[0]\n'
            'print(json.dumps(out))\n')
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-c', code, str(path), str(d)], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(answer='error')


def main():
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)

    def one(t):
        fam, n, p, i, raw, cnf = t
        path = d / f'{fam}_{n}_p{p}.cnf'
        path.write_bytes(W6.dimacs([list(c) for c in cnf]).encode())
        row = dict(instance=f'{fam}_{n}_p{p}', family=fam, n=n, clause_index=i, original=list(raw[i]), perturbed=list(cnf[i]),
                   sha256=hashlib.sha256(path.read_bytes()).hexdigest(), **classify(cnf, i))
        row['pair'] = x53(path, d, 'pair')
        ok = lambda r: r.get('answer') == 'SAT' and r.get('checked')
        if not ok(row['pair']):
            row['any'] = x53(path, d, 'any')
            if not ok(row['any']):
                row['cdcl600'] = cdcl(path, d)
        row['solved_by'] = 'pair' if ok(row['pair']) else 'any' if ok(row.get('any', {})) else \
            ('cdcl' if row.get('cdcl600', {}).get('checked') else row.get('cdcl600', {}).get('answer'))
        print(json.dumps({k: v for k, v in row.items() if k not in ('original', 'perturbed')}), flush=True)
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, instances()))
    s = dict(n=len(rows), by_class=dict(Counter(r['cls'] for r in rows)),
             solved_by=dict(Counter(r['solved_by'] for r in rows)),
             class_vs_solver={c: dict(Counter(r['solved_by'] for r in rows if r['cls'] == c)) for c in sorted({r['cls'] for r in rows})},
             invalid_models=sum(r[m].get('answer') == 'SAT' and not r[m].get('checked') for r in rows for m in ('pair', 'any') if m in r),
             cpu_max={m: max((r[m].get('cpu') or 0) for r in rows if m in r) for m in ('pair', 'any')},
             by_n={n: dict(Counter(r['solved_by'] for r in rows if r['n'] == n)) for n in (96, 128)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
