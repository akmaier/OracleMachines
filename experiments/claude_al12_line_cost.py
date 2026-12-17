"""AL12: does capacity checking over a line-indexed source (AK8's verify_capacity_lines.py, oracle-cert-4L) stay below
1 s on o5_64 and W6 02870, where 63 of 64 holes are references? CLI CPU (best of 5, user + system of the child), the
interpreter + import cost, and in-process stage times: read + hash + JSON, layout check, one C-level parse, line map,
the 64 canonical forms from token slices, the carrier's RUP proof.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_al12_line_cost AK8_WORK
(AK8_WORK holds o5_64_4L / w6_02870_4L as written by experiments.claude_ak8_line_capacity.)
Written by Opus (Claude Opus 5.5) for todo.md task AL12.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

sys.path.insert(0, 'verifier')
import verify_capacity_lines as VL      # noqa: E402
import verify_certificate as V1         # noqa: E402

OUT = Path('experiments/results/al12-line-index-cost')


def child(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(cmd, capture_output=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime


def main(work):
    OUT.mkdir(parents=True, exist_ok=True)
    T = time.process_time
    out = {}
    for name in ('o5_64', 'w6_02870'):
        p = str(Path(work) / f'{name}_4L')
        best = min(child([sys.executable, 'verifier/verify_capacity_lines.py', p + '.cert.json']) for _ in range(5))
        startup = child([sys.executable, '-c', 'import sys; sys.path.insert(0, "verifier"); import verify_capacity_lines'])
        t0 = T(); raw = open(p + '.cnf', 'rb').read(); hashlib.sha256(raw).hexdigest(); L = json.load(open(p + '.cert.json')); t1 = T()
        lines = VL.body_lines(raw); t2 = T(); B = VL.Body(raw, lines); t3 = T()
        ks = [B.ks(h.get('local_lines', [])) for h in L['holes']]; t4 = T()
        for h, k in zip(L['holes'], ks):
            B.canon_signed(h['lits'], k)
        t5 = T()
        h, k = next((h, k) for h, k in zip(L['holes'], ks) if 'proof' in h)
        loc, lits = B.lists(k), h['lits']
        top = max([abs(l) for cl in loc for l in cl] + [abs(l) for l in lits])
        V1.check_rup(V1.normalize(loc + V1.at_least(list(lits), h['c'] + 1, top)), h['proof']); t6 = T()
        out[name] = dict(cli_best_of_5=round(best, 3), interpreter_and_imports=round(startup, 3), read_hash_json=round(t1 - t0, 3),
                         layout=round(t2 - t1, 3), parse=round(t3 - t2, 3), line_map=round(t4 - t3, 3), canon_64=round(t5 - t4, 3),
                         carrier_proof=round(t6 - t5, 3), refs=sum('ref' in h for h in L['holes']), holes=len(L['holes']))
        print(name, out[name], flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(out, load=os.getloadavg()), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
