"""V20-20 / V20-21: the Langford first miss beyond U19-17 / U19-18 (n = 25-32 all decided; n = 31, 32 SAT only by the
CDCL fallback at 8.4-8.7 s). Langford pairs L(2, n), SAT side n = 35, 36, 39, 40 and UNSAT side n = 33, 34, 37, 38 (truth by the classical theorem: SAT iff n = 0, 3 mod 4), AC17's encoding (AC17.langford) and
blinding (seed 'ac17:blind:' + canonical hash, as AC17 -- the bytes are the ones AC17's generator would produce for
these n). GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN; manifest committed before evaluation.
Arm: v7k23, one 10 s clock per source, v11 replay (AQ4.evaluate's harness).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_v20_20_langford generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks V20-20 and V20-21 (from U19-17's module; only n and OUT changed).
"""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path('experiments/results/v20-20-langford')


def generate(work):
    import experiments.claude_ac17_lineages as AC17
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    man = []
    for n in (33, 34, 35, 36, 37, 38, 39, 40):
        cnf, truth = AC17.langford(n)
        ch = hashlib.sha256(AC17.dimacs(cnf)).hexdigest()
        raw = AC17.dimacs(AC17.blind(cnf, f'ac17:blind:{ch}'))
        h = hashlib.sha256(raw).hexdigest()
        (d / f'{h[:16]}.cnf').write_bytes(raw)
        man.append(dict(name=h[:16], sha256=h, canonical_sha256=ch, n=n, k=0, kind='langford', truth=truth, n_clauses=len(cnf)))
        print(man[-1], flush=True)
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))


def evaluate(work):
    import experiments.claude_aq4_skyscrapers as AQ4
    AQ4.OUT = OUT
    AQ4.evaluate(work)


if __name__ == '__main__':
    {'generate': generate, 'evaluate': evaluate}[sys.argv[1]](sys.argv[2])
