"""W99: the 7 renamings W98 left open.

W98 timed out on 7 of W94's 64 signed renamings (mixed PHP n = 16-64,
binary_xor n = 64, adder k = 2 n = 64, adder k = 3 n = 32 / 64). Two
attempts per input, each cold (fresh process, RLIMIT_CPU = 10 s) and
checked by the standalone verifier on the original renamed bytes:
  blind_pigeon  W98's worker with W84's pigeon-first orientation tried
                before W52's (no generator knowledge)
  explicit      generator-assisted: the family's explicit certificate for
                the unrenamed instance (W76 / W82 / W89), mapped onto the
                renaming by W98's un-flip -- V88.rename only negates a
                reproducible set of variables, so the map is exact; this
                uses knowledge of the generator and is reported separately.

Run from the repository root: python3 -m experiments.claude_w99_open_renamings W94WORKDIR
Written by Opus (Claude Opus 5.5) for todo.md task W99.
"""
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

import experiments.claude_w98_unflip as W98

sys.path.insert(0, 'verifier')
import verify_certificate as VC   # noqa: E402

OUT = Path('experiments/results/w99-open-renamings')


def flip_set(raw, key):
    rng = random.Random(f'88:{key}')
    vs = sorted({abs(l) for c in raw for l in c})
    return {v for v in vs if rng.random() < 0.5}


def explicit(fam, n):
    import experiments.claude_w94_cold_new_families as W94
    for f, nn, make in W94.families():
        if f == fam and nn == n:
            return make()
    raise KeyError(fam)


def main(wd):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'certs'
    d.mkdir(exist_ok=True)
    open_ids = [json.loads(l) for l in open('experiments/results/w98-unflip/run.jsonl')]
    open_ids = [r for r in open_ids if r['result'] != 'certified']
    rows = []
    for r in open_ids:
        cnf_path = Path(wd) / 'src' / f'{r["id"]}.cnf'
        row = dict(id=r['id'], family=r['family'], n=r['n'])
        t0 = time.time()
        p = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_w98_unflip', 'one', str(cnf_path),
                            str(d), f'{r["id"]}_blind', '--pigeon-first'], capture_output=True, text=True)
        res = next((json.loads(l) for l in p.stdout.splitlines() if l.startswith('{') and 'result' in l), None)
        row['blind_pigeon'] = res['result'] if res else ('timeout' if p.returncode in (-24, -9, 152, 137) else 'error')
        row['blind_wall'] = round(time.time() - t0, 2)
        raw, cert = explicit(r['family'], r['n'])
        F = flip_set([tuple(c) for c in raw], f'w94:{r["family"]}:{r["n"]}')
        text = cnf_path.read_bytes()
        mapped = W98.unflip(dict(pigeons=cert['pigeons'], holes=cert['holes']), F)
        name = f'{r["id"]}_explicit'
        (d / f'{name}.cnf').write_bytes(text)
        (d / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', cnf_sha256=hashlib.sha256(text).hexdigest(),
                                                             **mapped)))
        t0 = time.process_time()
        ok, why = VC.verify(d / f'{name}.cert.json')
        row.update(explicit=ok, explicit_reason=why, explicit_verify_cpu=round(time.process_time() - t0, 2))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = dict(n=len(rows), blind_pigeon=sum(r['blind_pigeon'] == 'certified' for r in rows),
             explicit=sum(bool(r['explicit']) for r in rows),
             either=sum(r['blind_pigeon'] == 'certified' or bool(r['explicit']) for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
