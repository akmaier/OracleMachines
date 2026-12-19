"""R19-08: Skyscrapers n = 9 (AS8's generator and checked-V89 truth; AQ4's seeds 'aq4:9:<k>', k = 0, 1) against
the frozen union. GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.
Truth by checked solving instead of AQ4's exhaustive search (which did not finish at n = 7): the SAT member (all true
clues) is solvable by construction; for the UNSAT member the clues are tried in AQ4's seeded order and values in
increasing order, and the first changed clue for which V89 refutes the encoding -- its proof checked by
verify_rup_array -- is used (a V89 SAT answer has its model checked on every clause and the next change is tried).
Blinding as AC17 (seed 'r19-08:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay (AQ4.evaluate).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_r19_08_skyscrapers9 generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md task R19-08 (from AS8's module).
"""
import hashlib
import json
from pathlib import Path
import random
import sys

OUT = Path('experiments/results/r19-08-skyscrapers9')


def instances():
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_as9_futoshiki_large as AS9
    for n in (9,):
        for k in (0, 1):
            rng = random.Random(f'aq4:{n}:{k}')
            g = AQ4.latin(n, rng)
            clues = {key: AQ4.visible([g[r][c] for r, c in cells]) for key, cells in AQ4.lines_of(n).items()}
            yield dict(n=n, k=k, kind='true_clues', truth=True), AQ4.encode(n, clues)
            keys = sorted(clues)
            rng.shuffle(keys)
            bad, tried, info = None, 0, None
            for key in keys:
                for v in range(1, n + 1):
                    if v == clues[key]:
                        continue
                    c2 = dict(clues)
                    c2[key] = v
                    tried += 1
                    st, inf = AS9.checked(AQ4.encode(n, c2))
                    if st == 'UNSAT':
                        bad, info = c2, inf
                        break
                if bad:
                    break
            yield dict(n=n, k=k, kind='changed_clue', truth=False, tried=tried, truth_proof=info), AQ4.encode(n, bad)


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    import experiments.claude_ag6_presentation_audit as AG6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for m, cnf in instances():
        items.append((m, cnf))
        print(m, len(cnf), flush=True)
    AG6.uniqueness_check(((m['n'], m['k'], m['kind']), cnf) for m, cnf in items)
    man = []
    for m, cnf in items:
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'r19-08:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n_clauses=len(cnf), **m))
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_aq4_skyscrapers as AQ4
    AQ4.OUT = OUT
    AQ4.evaluate(work)


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
