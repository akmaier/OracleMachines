"""D17-05: can the five AC17 residuals be replayed from a clean checkout without a worker scratch directory?
Clean checkout: `git worktree add --detach CLEAN HEAD` (a fresh tree of the committed files, nothing from any scratch
directory); inside it, AC17's frozen generator (experiments.claude_ac17_lineages.generate) is run into CLEAN/work, and
the five residuals -- pebbling UNSAT h = 32, 48, 64 and SAT h = 48, 64 -- are compared by full sha256 with the
committed manifest. Then the three archived arms (v7k23 = claude_x257_cdcl_first, v7j = claude_x125_policy_v7i,
v7k23t = claude_x251_php_table) are run on each residual twice, in two rotated orders (rotation k and k + 1 of AC17's
order), each call `python -m ARM one SRC None CERTS TAG` with cwd = CLEAN (one 10 s clock in the worker); every returned
artifact is bound to its input (its cnf_sha256 must equal the source's full digest) and replayed by v11 / verify_model.
Reported per arm separately.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_d17_05_ac17_clean CLEAN
Written by Opus (Claude Opus 5.5) for todo.md task D17-05.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/d17-05-ac17-clean').resolve()
ARMS = {'v7k23': 'experiments.claude_x257_cdcl_first', 'v7j': 'experiments.claude_x125_policy_v7i',
        'v7k23t': 'experiments.claude_x251_php_table'}


def main(clean):
    clean = Path(clean).resolve()
    repo = Path.cwd()
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    if not clean.exists():
        subprocess.run(['git', 'worktree', 'add', '--detach', str(clean), head], check=True, capture_output=True)
    py = sys.executable
    work = clean / 'work'
    gen = subprocess.run([py, '-c', 'import sys; sys.path.insert(0, "."); import experiments.claude_ac17_lineages as A; A.generate(sys.argv[1])', str(work)],
                         cwd=clean, capture_output=True, text=True)
    man = {m['name']: m for m in json.loads((repo / 'experiments/results/ac17-lineages/manifest.json').read_text())}
    regen = {m['name']: m for m in json.loads((clean / 'experiments/results/ac17-lineages/manifest.json').read_text())}
    res = [m for m in man.values() if m['family'] == 'pebbling' and (m['size'] in (48, 64) or (m['size'] == 32 and not m['truth']))]
    res.sort(key=lambda m: m['name'])
    assert len(res) == 5
    out = dict(head=head, clean=str(clean), generate_rc=gen.returncode, manifest_identical=regen == man, sources=[], calls=[])
    order = list(ARMS)
    for k, m in enumerate(res):
        p = work / 'src' / f"{m['name']}.cnf"
        full = hashlib.sha256(p.read_bytes()).hexdigest()
        out['sources'].append(dict(name=m['name'], size=m['size'], truth=m['truth'], manifest_sha256=m['sha256'], regenerated_sha256=full,
                                   match=full == m['sha256']))
        certs = clean / 'certs'
        certs.mkdir(exist_ok=True)
        for rep in range(2):
            rot = (k + rep) % 3
            for a in order[rot:] + order[:rot]:
                tag = f"{m['name']}_r{rep}__{a}"
                for q in certs.glob(f'{tag}.*'):
                    q.unlink()
                pr = subprocess.run([py, '-W', 'ignore', '-m', ARMS[a], 'one', str(p), 'None', str(certs), tag], cwd=clean, capture_output=True, text=True)
                ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
                fin = next((e for e in ev if 'final' in e), None)
                r = dict(name=m['name'], rep=rep, order='/'.join(order[rot:] + order[:rot]), arm=a,
                         result=fin['final'] if fin else 'timeout', route=fin.get('route') if fin else None, cpu=fin['cpu'] if fin else 10.0,
                         load=round(os.getloadavg()[0], 2))
                if r['result'] == 'certified':
                    art = certs / f'{tag}.cert.json' if (certs / f'{tag}.cert.json').exists() else certs / f'{tag}.model.json'
                    bound = json.loads(art.read_text()).get('cnf_sha256')
                    r['artifact'] = art.name
                    r['bound_to_input'] = bound == full
                    sys.path.insert(0, str(repo))
                    import experiments.claude_x207_replay_v8 as R
                    cwd = os.getcwd()
                    os.chdir(clean)
                    r['replay'] = R.replay(certs, tag, verifier='verifier/verify_certificate_v11.py')
                    os.chdir(cwd)
                out['calls'].append(r)
                print(json.dumps(r), flush=True)
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok') and r.get('bound_to_input')
    out['per_arm'] = {a: {m['name']: [ok(r) for r in out['calls'] if r['arm'] == a and r['name'] == m['name']] for m in res} for a in ARMS}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'run.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(dict(manifest_identical=out['manifest_identical'], sources=out['sources'], per_arm=out['per_arm']), indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
