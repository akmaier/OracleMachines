"""X97: near-miss controls for X90's blind binary-value adder proofs (negative control, after X90).

Inputs: W6's 12 UNSAT wphp_adder sources and W94's 24 adder sources (all
UNSAT), each perturbed X58-style in a non-pigeon clause (index >= number of
pigeon clauses, the leading clauses of these generators; checked by
X60's pigeon family): 'flip' one literal's sign, 'drop' the clause, 'dup'
append a copy; 3 seeded perturbations per kind per source (seed 97097).
Truth: V89's CDCL in a child process with a 30 s wall cap ('unknown' when it
does not finish); 'dup' keeps the source's truth. X90's worker runs cold,
RLIMIT_CPU = 10 s. A certificate on a SAT perturbation would be a verifier
failure (v4 checks every claim, so none is expected); declines are recorded
by stage.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x97_x90_nearmiss W6DIR W94DIR WORKDIR
  python3 -m experiments.claude_x97_x90_nearmiss truth CNF      (truth worker)
Written by Opus (Claude Opus 5.5) for todo.md task X97.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

import experiments.claude_w6_cold_union as W6
import experiments.claude_x90_binary_fallback as X90

sys.path.insert(0, 'verifier')
import verify_model as VM   # noqa: E402

OUT = Path('experiments/results/x97-x90-nearmiss')
PER = 3


def truth_worker(cnf_path):
    import experiments.claude_v89_fast_cdcl as V89
    cnf = [tuple(c) for c in VM.read_dimacs(Path(cnf_path).read_bytes())]
    st, _ = V89.cdcl(cnf, Counter())
    print(json.dumps(dict(status=st)), flush=True)


def truth(p):
    try:
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x97_x90_nearmiss', 'truth', str(p)],
                            capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    st = ev[-1]['status'] if ev else None
    return True if st == 'SAT' else False if st == 'UNSAT' else None


def perturb(cnf, m, kind, rng):
    out = list(cnf)
    i = rng.randrange(m, len(out))
    if kind == 'flip':
        c = list(out[i])
        j = rng.randrange(len(c))
        c[j] = -c[j]
        out[i] = tuple(c)
    elif kind == 'drop':
        del out[i]
    else:
        out.append(out[i])
    return out, i


def main(w6, w94, work):
    import experiments.claude_w84_pigeon_orientation as W84
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(exist_ok=True)
    rng = random.Random(97097)
    items = []
    for panel, d, keep in (('w6', w6, lambda n: n.startswith('wphp_adder_') and '_sat_' not in n), ('w94', w94, lambda n: 'adder' in n)):
        for s in json.loads((Path(d) / 'sources.json').read_text()):
            name = (s.get('aliases') or [{}])[0].get('name', '')
            if not keep(name):
                continue
            cnf = [tuple(c) for c in VM.read_dimacs((Path(d) / 'src' / f"{s['id']}.cnf").read_bytes())]
            fam = {tuple(c) for c in W84.pigeon_family(cnf)}
            m = 0
            while m < len(cnf) and tuple(cnf[m]) in fam:
                m += 1
            for kind in ('flip', 'drop', 'dup'):
                for t in range(PER):
                    pc, i = perturb(cnf, m, kind, rng)
                    text = W6.dimacs([list(c) for c in pc]).encode()
                    p = work / 'src' / f"{panel}_{s['id']}_{kind}{t}.cnf"
                    p.write_bytes(text)
                    items.append(dict(panel=panel, id=s['id'], name=name, kind=kind, rep=t, clause=i, pigeons=m,
                                      source_truth=s.get('truth'), path=str(p), sha256=hashlib.sha256(text).hexdigest()))

    def one(it):
        tr = it['source_truth'] if it['kind'] == 'dup' else truth(it['path'])
        return dict({k: v for k, v in it.items() if k != 'path'}, truth=tr, x90=X90.call(Path(it['path']), work / 'certs'))
    rows = []
    with ThreadPoolExecutor(2) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(one, items):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
            print(json.dumps(dict(name=r['name'], kind=r['kind'], truth=r['truth'], x90=(r['x90']['result'], r['x90'].get('stage'), r['x90']['cpu']))), flush=True)
    lab = lambda x: x['result'] if x['result'] != 'declined' else f"declined:{x.get('stage')}"
    s = dict(n=len(rows), certified_on_sat=sum(r['x90']['result'] == 'certified' and r['truth'] is True for r in rows),
             rejected=sum(r['x90']['result'] == 'rejected' for r in rows),
             by_kind_truth={f"{k}/{t}": dict(Counter(lab(r['x90']) for r in rows if r['kind'] == k and str(r['truth']) == t))
                            for k in ('flip', 'drop', 'dup') for t in ('True', 'False', 'None')
                            if any(r['kind'] == k and str(r['truth']) == t for r in rows)})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'truth':
        truth_worker(sys.argv[2])
    else:
        main(*sys.argv[1:4])
