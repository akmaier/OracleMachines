"""AS9 (with AS3): Futoshiki n = 9, 10, 11 -- AR4's generator and seeds ('ar4:<n>:<k>'), k = 0, 1 -- against the frozen
union. GENERATOR, TRUTH, BLINDING AND PROTOCOL FROZEN HERE BEFORE ANY UNION RUN.
Instances: as AR4.instances (random Latin square, each adjacent pair's true inequality with probability 1/2; SAT member
= all true clues; UNSAT member = the first clue in seeded order whose reversal leaves no solution, cumulative reversal
if none), except the truth test per candidate reversal: AR4's exhaustive count with a node cap of 200,000; if the cap
is hit, V89 decides and is checked (SAT: the model on every clause; UNSAT: its proof by verify_rup_array). The method
and CPU of each decision are recorded in the manifest; for the UNSAT members, V89's checked refutation of the chosen
source (lines, CDCL and check CPU) is recorded as AS3's result (re-run on the final source if exhaustive search had
decided it).
Blinding as AC17 (seed 'as9:blind:' + canonical hash); AG6's uniqueness check; manifest committed before evaluation.
Arm: the frozen union v7k23, one 10 s CPU clock per source, v11 replay (AQ4.evaluate).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_as9_futoshiki_large generate WORK | evaluate WORK
Written by Opus (Claude Opus 5.5) for todo.md tasks AS9 and AS3.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/as9-futoshiki-large')
CAP = 200_000


def checked(cnf):
    """('SAT' | 'UNSAT', info) by V89, checked."""
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import verify_rup_array as VRA
    t = time.process_time()
    st, ev = V89.cdcl([list(c) for c in cnf], Counter())
    t1 = time.process_time()
    if st == 'SAT':
        ok = all(any(ev.get(abs(l)) == (l > 0) for l in c) for c in cnf)
        info = dict(cdcl_cpu=round(t1 - t, 2), check=ok)
    else:
        ok = VRA.check_rup([list(c) for c in cnf], ev)[0]
        info = dict(cdcl_cpu=round(t1 - t, 2), lines=len(ev), check=bool(ok), check_cpu=round(time.process_time() - t1, 2))
    assert ok
    return st, info


def truth_unsat(n, clues):
    """(is UNSAT, method, info)"""
    import experiments.claude_ar4_futoshiki as AR4
    AR4.CAP = CAP
    t = time.process_time()
    c = AR4.count(n, clues, 1)
    if c is not None:
        return c == 0, 'exhaustive', dict(cpu=round(time.process_time() - t, 2))
    st, info = checked(AR4.encode(n, clues))
    return st == 'UNSAT', 'v89_checked', info


def instances():
    import experiments.claude_aq4_skyscrapers as AQ4
    import experiments.claude_ar4_futoshiki as AR4
    for n in (9, 10, 11):
        for k in (0, 1):
            rng = random.Random(f'ar4:{n}:{k}')
            g = AQ4.latin(n, rng)
            clues = AR4.clues_of(n, g, rng)
            yield dict(n=n, k=k, kind='true_clues', truth=True, clues=len(clues)), AR4.encode(n, clues)
            order = list(range(len(clues)))
            rng.shuffle(order)
            bad, tried, methods = None, 0, Counter()
            for i in order:
                tried += 1
                c2 = list(clues)
                c2[i] = (clues[i][1], clues[i][0])
                u, m, _ = truth_unsat(n, c2)
                methods[m] += 1
                if u:
                    bad, how = c2, m
                    break
            reversed_ = 1
            if bad is None:
                c2, reversed_ = list(clues), 0
                for i in order:
                    c2[i] = (clues[i][1], clues[i][0])
                    reversed_ += 1
                    u, m, _ = truth_unsat(n, c2)
                    methods[m] += 1
                    if u:
                        bad, how = c2, m
                        break
            cnf = AR4.encode(n, bad)
            st, ref = checked(cnf)
            assert st == 'UNSAT'
            yield dict(n=n, k=k, kind='reversed_clue', truth=False, clues=len(clues), tried=tried, reversed=reversed_,
                       truth_method=how, truth_methods=dict(methods), as3=ref), cnf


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
        raw = AC17.dimacs(AC17.blind(cnf, f'as9:blind:{ch}'))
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
