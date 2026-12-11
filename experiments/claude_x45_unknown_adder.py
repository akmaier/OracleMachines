"""X45: decide X24's three unknown adder n = 64 perturbations.

X24 / X30: adder PHP(128, 64) siblings with one perturbed literal (X24's
panel, seed 24024: perturbed8, perturbed13, perturbed19) were decided by
no arm in 10 s; X24's oracle matching left 1-2 pigeons unplaced after
searching every hole. Here, per instance:
  hole       the hole whose component contains the perturbed clause, and
             whether that hole is still symmetric (all k-subsets feasible,
             tested on 40 seeded subsets by V89 on the component)
  oracle     X24's oracle matching, no slice
  cdcl       V89 CDCL with a 30-minute CPU slice; SAT: the model is checked by
             verify_model; UNSAT: the RUP trace is checked by the standalone
             verifier (kind rup)
Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x45_unknown_adder
Written by Opus (Claude Opus 5.5) for todo.md task X45.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_w6_cold_union as W6
import experiments.claude_x6_sat_siblings as X6
import experiments.claude_x24_oracle_matching as X24

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x45-unknown-adder')
NAMES = ('perturbed8', 'perturbed13', 'perturbed19')


def main():
    import experiments.claude_w84_pigeon_orientation as W84
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    orig = [tuple(c) for c in X6.sibling('adder', 64)]
    rows = []
    for fam, n, name, cnf in X24.panel():
        if fam != 'adder' or n != 64 or name not in NAMES:
            continue
        cnf = [tuple(c) for c in cnf]
        diff = [i for i, (a, b) in enumerate(zip(orig, cnf)) if a != b]
        row = dict(instance=name, perturbed_clause_index=diff, original=list(orig[diff[0]]), perturbed=list(cnf[diff[0]]))
        fam_ = W84.pigeon_family(cnf)
        famset = {tuple(c) for c in fam_}
        parent = {}

        def find(v):
            while parent.setdefault(v, v) != v:
                parent[v] = parent[parent[v]]
                v = parent[v]
            return v
        for c in cnf:
            if tuple(c) in famset:
                continue
            for l in c[1:]:
                a, b = find(abs(c[0])), find(abs(l))
                if a != b:
                    parent[a] = b
        h = find(abs(cnf[diff[0]][0]))
        comp = [c for c in cnf if tuple(c) not in famset and find(abs(c[0])) == h]
        occ = [l for c in fam_ for l in c if find(abs(l)) == h]
        rng = random.Random(45045)
        sym = Counter()
        for _ in range(40):
            S = set(rng.sample(occ, 2))
            st, _m = X6.cdcl(comp + [(l,) if l in S else (-l,) for l in occ])
            sym[st] += 1
        row.update(hole_pigeon_literals=len(occ), hole_clauses=len(comp), two_subsets_feasible=dict(sym))
        st = Counter()
        t0 = time.process_time()
        m = X24.oracle_matching(cnf, st)
        row.update(oracle=X24.ok(cnf, m), oracle_calls=st['oracle_calls'], unplaced=st['unplaced'],
                   oracle_cpu=round(time.process_time() - t0, 2))
        t0 = time.process_time()
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 1800.0)
        except (V93.Slice, TimeoutError):
            r = None
        row['cdcl'] = r[0] if r else 'budget'
        row['cdcl_cpu'] = round(time.process_time() - t0, 1)
        text = W6.dimacs([list(c) for c in cnf]).encode()
        h_ = hashlib.sha256(text).hexdigest()
        if r and r[0] == 'SAT':
            (d / f'{name}.cnf').write_bytes(text)
            (d / f'{name}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h_,
                                                                  true=sorted(v for v, b in r[1].items() if b))))
            row['checked'], row['reason'] = VM.verify(d / f'{name}.model.json')
        elif r and r[0] == 'UNSAT':
            (d / f'{name}.cnf').write_bytes(text)
            (d / f'{name}.rup').write_text(''.join(' '.join(map(str, c)) + ' 0\n' for c in r[1]))
            (d / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=h_, kind='rup', proof=f'{name}.rup')))
            t0 = time.process_time()
            row['checked'], row['reason'] = VC.verify(d / f'{name}.cert.json')
            row['proof_lines'] = len(r[1])
            row['verify_cpu'] = round(time.process_time() - t0, 1)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
