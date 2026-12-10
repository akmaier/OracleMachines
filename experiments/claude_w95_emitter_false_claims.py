"""W95: W92's UP-guided emitter on false hole claims (negative control).

A satisfiable PHP(kn, n) is not a test of the hole emitter: its holes still
hold at most k, so each hole claim is true and only the Hall count fails.
The real negative control is a FALSE hole claim: ask the emitter to prove
capacity k - 1 for an at-most-k encoding (an assignment with k true
literals satisfies the hole's clauses, so no refutation exists).
Cases: V72's adder at k = 1, 2, 3 claimed at k - 1 (k = 1 -> claim 0 is
outside the verifier's range; use the claim 'at most 0' via c = 1 for a
hole encoded at most 1 ... skipped) -- here k = 2, 3 claimed at 1, 2 (W92),
and V62's totalizer at k = 2, 3 claimed at 1, 2 (W93's emitter).
Expected: the emitter raises (a branch that unit propagation does not
close). If it ever returned lines, the certificate is written and checked
by the standalone verifier: it must be rejected. Reported: raised /
rejected / accepted (must be 0), time to failure, lines emitted before
failure. n = 8, 16, 32.

Run from the repository root: python3 -m experiments.claude_w95_emitter_false_claims
Written by Opus (Claude Opus 5.5) for todo.md task W95.
"""
import json
from pathlib import Path
import time

import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v100_emit_parity as V100
import experiments.claude_w89_adder_tree_counter as W89
import experiments.claude_w90_totalizer_tree_counter as W90
import experiments.claude_w92_adder_up_tree as W92
import experiments.claude_w93_totalizer_up_tree as W93

OUT = Path('experiments/results/w95-emitter-false-claims')


def hole(enc, k, n):
    m = k * n + 1
    x = lambda i, j: i * n + j + 1
    pigeons = [[x(i, j) for j in range(n)] for i in range(m)]
    fresh = V62.Fresh(m * n)
    holes = []
    for j in range(n):
        vs = [x(i, j) for i in range(m)]
        if enc == 'adder':
            local, st = W89.adder_tree_k(vs, k, fresh)
        else:
            local, st = W90.totalizer_tree(vs, k, fresh)
        holes.append((vs, [list(c) for c in local], st))
    raw = [tuple(p) for p in pigeons] + [tuple(c) for _, local, _ in holes for c in local]
    return raw, pigeons, holes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    rows = []
    for enc in ('adder', 'totalizer'):
        for k in (2, 3):
            for n in (8, 16, 32):
                raw, pigeons, holes = hole(enc, k, n)
                vs0, local0, st0 = holes[0]
                claim = k - 1
                lines_before = []
                saved = W92.Emitter.emit

                def emit(self, c, saved=saved):
                    saved(self, c)
                    lines_before.append(1)
                W92.Emitter.emit = emit
                t0 = time.process_time()
                try:
                    pr = (W92.proof if enc == 'adder' else W93.proof)(vs0, local0, st0, claim)
                    outcome = 'returned'
                except AssertionError as ex:
                    pr, outcome = None, 'raised'
                    reason = str(ex)[:80]
                finally:
                    W92.Emitter.emit = saved
                row = dict(encoding=enc, k=k, claim=claim, n=n, outcome=outcome, cpu=round(time.process_time() - t0, 3),
                           lines_before_failure=len(lines_before))
                if pr is not None:
                    hs = [dict(lits=vs0, c=claim, local=local0, counter='tree', proof=pr)]
                    name = f'{enc}_{k}_{n}'
                    V100.write(d, name, raw, dict(kind='capacity_hall', pigeons=pigeons, holes=hs))
                    v = V100.verify(d)[name]
                    row['verified'] = v['verified']
                else:
                    row['reason'] = reason
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = dict(n=len(rows), raised=sum(r['outcome'] == 'raised' for r in rows),
             returned=sum(r['outcome'] == 'returned' for r in rows),
             accepted=sum(bool(r.get('verified')) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
