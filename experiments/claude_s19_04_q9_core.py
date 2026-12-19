"""S19-04: can AT11's Q9 disjointness core (12,531 hint-derived pairs) be shrunk enough to bring the certificate below
200k lines? Iterated hint cores: refute cover + current core with V89, take the pairs AN6's hints reference, repeat to a
fixpoint (each round one V89 call); then the certificate size implied by the final core (AT11's other parts unchanged:
onto 115,182, class 75,546, cover 810; disjointness 10 lines per pair; exact cover = the final refutation's lines).
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_04_q9_core
Written by Opus (Claude Opus 5.5) for todo.md task S19-04.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import time

OUT = Path('experiments/results/s19-04-q9-core')


def main():
    import experiments.claude_an6_fast_hints as AN6
    import experiments.claude_an7_queens_partition as AN7
    import experiments.claude_v89_fast_cdcl as V89
    AN7.n = AN7.k = 9
    OUT.mkdir(parents=True, exist_ok=True)
    sols = AN7.solutions()
    U = {s: i + 1 for i, s in enumerate(sols)}
    cover = [[U[s] for s in sols if s[r] == c] for r in range(9) for c in range(9)]
    core = [(a, b) for a, b in combinations(sols, 2) if any(a[r] == b[r] for r in range(9))]
    rounds = []
    while True:
        t = time.process_time()
        cl = cover + [[-U[a], -U[b]] for a, b in core]
        st, pr = V89.cdcl([list(c) for c in cl], Counter())
        assert st == 'UNSAT'
        hp = AN6.hint_fast([tuple(c) for c in cl], [], pr)
        used = sorted({h for _, hs in hp for h in hs if len(cover) < h <= len(cl)})
        new = [core[h - len(cover) - 1] for h in used]
        rounds.append(dict(pairs_in=len(core), refutation_lines=len(pr), pairs_used=len(new), cpu=round(time.process_time() - t, 2)))
        print(json.dumps(rounds[-1]), flush=True)
        if len(new) >= len(core) or len(rounds) >= 30:
            break
        core = new
    final = rounds[-1]
    lines = 115182 + 75546 + 810 + 10 * final['pairs_used'] + final['refutation_lines']
    out = dict(rounds=rounds, final_pairs=final['pairs_used'], implied_lines=lines, below_200k=lines < 200000)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(dict(final_pairs=out['final_pairs'], implied_lines=lines)))


if __name__ == '__main__':
    main()
