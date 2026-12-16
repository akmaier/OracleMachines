"""AF8: a structural proof of table == adder layer equivalence (AE10's miter) without search -- is it < 5 s for s <= 12?

Miter (AE10.miter): table layer T and adder layer A over shared x_0 (s bits) and c, outputs apart, d_b <-> o_T,b xor
o_A,b, clause (d_1 v .. v d_s). Proof:
  leaves  for every v in 0 .. 2^s - 1 and e in {0, 1}: (not[x_0 = v] v not[c = e]) -- RUP: with x_0 = v and c = e the
          table's clauses force o_T = v + 1 + e, the adder's propagation forces o_A = v + 1 + e, so every d_b is false
          and (d_1 v .. v d_s) conflicts
  tree    a prefix tree over the s + 1 input bits (c first, then x bits): each internal node's clause is the resolvent
          of its two children (RUP from them), down to the empty clause
2^(s+1) leaves + 2^(s+1) - 1 internal lines. Built directly (no solver); checked by check_rup on the miter; the wrong
table layer's miter must reject the proof (at the altered transition's leaf). s = 1 .. 12, CPU at host load recorded.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_af8_layer_structural
Written by Opus (Claude Opus 5.5) for todo.md task AF8.
"""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/af8-layer-structural')


def proof(s):
    x = lambda b: b + 1
    c = 2 * s + 1
    bits = [c] + [x(b) for b in range(s)]               # c first, then x_0 bits
    def lits(val, k):
        """not[first k bits = val's low k bits] as a clause (val bit 0 is c, bits 1.. are x)"""
        return [(-bits[i] if (val >> i) & 1 else bits[i]) for i in range(k)]
    lines = []
    n = s + 1
    for k in range(n, -1, -1):
        for val in range(2 ** k):
            lines.append(lits(val, k))
    return lines


def main():
    import experiments.claude_ae10_layer_miter as AE10
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    load0 = os.getloadavg()
    for s in range(1, 13):
        t0 = time.process_time()
        pf = proof(s)
        build = time.process_time() - t0
        row = dict(s=s, lines=len(pf), build_cpu=round(build, 4))
        for wrong in (False, True):
            cnf = AE10.miter(s, wrong)
            t0 = time.process_time()
            ok, why = VC.check_rup(VC.normalize([list(c) for c in cnf]), pf)
            row['wrong' if wrong else 'equivalent'] = dict(ok=bool(ok), why=str(why)[:60], check_cpu=round(time.process_time() - t0, 3))
        row['total_cpu'] = round(build + row['equivalent']['check_cpu'], 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows, load=[load0, os.getloadavg()]), indent=1))


if __name__ == '__main__':
    main()
