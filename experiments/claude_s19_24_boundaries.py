"""S19-24: do the D17 panel notes' boundary rows (column D) behave as stated on a rerun? One v7k23 call each (AE6.call,
10 s clock, v11 replay, load recorded) on the panels' frozen blinded sources: ak4 Q6 / 6 (2ddf9e13), ak12 C9
(e59b3691), am4 knight n = 6 (6d474770), ap4 15 x 15 solvable (00ee162b), as8 n = 8 SAT (bfbcb3ce), ac17 pebbling
d9748eb3; each compared with the boundary claimed in the column-D note.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_s19_24_boundaries SCRATCH WORK
Written by Opus (Claude Opus 5.5) for todo.md task S19-24.
"""
import json
import os
from pathlib import Path
import sys

OUT = Path('experiments/results/s19-24-boundaries')
ROWS = [('P01 ak4 Q6/6', 'ak4/src/2ddf9e13ee510b4c.cnf', 'timeout'), ('P02 ak12 C9', 'ak12/src/e59b369181c18236.cnf', 'timeout'),
        ('P03 am4 knight n=6', 'am4/src/6d47477002dd4522.cnf', 'timeout'), ('P05 ap4 15x15 solvable', 'ap4/src/00ee162b0ea2544e.cnf', 'timeout'),
        ('P07 as8 n=8 SAT', 'as8/src/bfbcb3cec779be81.cnf', 'certified near the clock'),
        ('P14 ac17 d9748eb3', 'd17pa/ac17-lineages/src/d9748eb30378b8eb.cnf', 'certified at 8.9 s originally; timeout on reproduction')]


def main(scratch, work):
    import experiments.claude_ae6_v7k25a as AE6
    import experiments.claude_x207_replay_v8 as R
    scratch, work = Path(scratch), Path(work)
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    out = []
    for label, rel, claim in ROWS:
        p = scratch / rel
        load = round(os.getloadavg()[0], 2)
        r = AE6.call('experiments.claude_x257_cdcl_first', p, certs, p.stem)
        r.pop('pre_cpu', None)
        if r['result'] == 'certified':
            r['replay'] = R.replay(certs, p.stem, verifier='verifier/verify_certificate_v11.py')
        out.append(dict(row=label, source=p.stem, claim=claim, load=load, **r))
        print(json.dumps(out[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    sys.path.insert(0, 'verifier')
    main(sys.argv[1], sys.argv[2])
