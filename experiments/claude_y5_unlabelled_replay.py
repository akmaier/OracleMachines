"""Y5: replay the 81 X105 certifications whose sources had no prior truth label (December 12 review).

The 81 rows (X26 78, X83 3) were certified by v7 through pair-first, i.e. as SAT models. Here each source is
re-materialized and re-decided from scratch:
  1. v7 (X105's frozen worker, manifest checked) runs cold, RLIMIT_CPU = 10 s, with truth withheld ('None'),
     writing its model into a fresh directory
  2. a clean checker: verifier/verify_model.py run as a separate isolated process (python3 -I, standard library
     only) over that directory; its per-file verdicts are recorded
  3. per source: established verdict, byte sha256, normalized hash (sorted, deduplicated clauses), model size
     (true variables, file bytes) and the replay command
  4. "newly distinct" sources: those whose normalized hash matches no source with a truth label in W6, W24,
     W94, W114 or X83's labelled rows; each gets a signed renaming (V88.rename) and a shuffled copy (X75.transform),
     re-decided the same way
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_y5_unlabelled_replay SCRATCH
(SCRATCH holds the prepared panels as SCRATCH/x26, SCRATCH/x83, SCRATCH/w6, ...)
Written by Opus (Claude Opus 5.5) for todo.md task Y5.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path('experiments/results/y5-unlabelled-replay')


def norm_hash(cnf):
    return hashlib.sha256(json.dumps(sorted({tuple(sorted(set(c))) for c in cnf})).encode()).hexdigest()


def decide(cnf_path, d, name):
    """v7 cold with truth withheld; returns its final event (route, answer, cpu)."""
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x105_policy_v7', 'one', str(cnf_path), 'None', str(d), name],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), answer=fin.get('answer'), cpu=fin['cpu'])
    return dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', route=None, answer=None, cpu=10.0)


def clean_check(d):
    pr = subprocess.run(['python3', '-I', str(Path('verifier/verify_model.py').resolve()), str(d)], capture_output=True, text=True)
    out = {}
    for l in pr.stdout.splitlines():
        if l.startswith('{'):
            e = json.loads(l)
            if 'model' in e:
                out[e['model']] = e
    return out, pr.stdout[-2000:]


def main(scratch):
    import experiments.claude_u1_union as U
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_x105_policy_v7 as X105
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    for f, hh in json.loads(X105.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after freezing'
    scratch = Path(scratch)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open('experiments/results/x105-policy-v7/run.jsonl')]
    todo = [r for r in rows if r['truth'] is None and r['x105']['result'] == 'certified']
    labelled = set()
    for p in ('w6', 'w24', 'w94', 'w114', 'x83'):
        for s in json.loads((scratch / p / 'sources.json').read_text()):
            if s.get('truth') is not None:
                labelled.add(norm_hash([tuple(c) for c in VM.read_dimacs((scratch / p / 'src' / f"{s['id']}.cnf").read_bytes())]))
    work = scratch / 'y5'
    (work / 'models').mkdir(parents=True, exist_ok=True)
    (work / 'variants' / 'src').mkdir(parents=True, exist_ok=True)

    def one(r):
        src = scratch / r['panel'] / 'src' / f"{r['id']}.cnf"
        raw = src.read_bytes()
        cnf = [tuple(c) for c in VM.read_dimacs(raw)]
        name = f"{r['panel']}_{r['id']}"
        res = decide(src, work / 'models', name)
        return dict(panel=r['panel'], id=r['id'], sha256=hashlib.sha256(raw).hexdigest(), norm_sha256=norm_hash(cnf),
                    clauses=len(cnf), x105=r['x105'], replay=res, newly_distinct=norm_hash(cnf) not in labelled,
                    command=f"python3 -m experiments.claude_x105_policy_v7 one {r['panel']}/src/{r['id']}.cnf None OUTDIR {name}; "
                            f"python3 -I verifier/verify_model.py OUTDIR")
    with ThreadPoolExecutor(3) as ex:
        out = list(ex.map(one, todo))
    checks, tail = clean_check(work / 'models')
    for o in out:
        mf = work / 'models' / f"{o['panel']}_{o['id']}.model.json"
        o['model_file_bytes'] = mf.stat().st_size if mf.exists() else None
        o['model_true_vars'] = len(json.loads(mf.read_text())['true']) if mf.exists() else None
        o['clean_check'] = checks.get(mf.name)
    variants = []
    for o in [o for o in out if o['newly_distinct']]:
        cnf = [tuple(c) for c in VM.read_dimacs((scratch / o['panel'] / 'src' / f"{o['id']}.cnf").read_bytes())]
        for tag, v in (('signed', V88.rename(cnf, f"y5:{o['id']}")), ('shuffled', X75.transform(cnf, 505050))):
            text = W6.dimacs([list(c) for c in v]).encode()
            p = work / 'variants' / 'src' / f"{o['panel']}_{o['id']}_{tag}.cnf"
            p.write_bytes(text)
            variants.append(dict(base=f"{o['panel']}_{o['id']}", variant=tag, sha256=hashlib.sha256(text).hexdigest(), path=str(p)))
    (work / 'variants' / 'models').mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        vres = list(ex.map(lambda v: decide(v['path'], work / 'variants' / 'models', Path(v['path']).stem), variants))
    vchecks, _ = clean_check(work / 'variants' / 'models')
    for v, r_ in zip(variants, vres):
        v.update(replay=r_, clean_check=vchecks.get(Path(v['path']).stem + '.model.json'))
        del v['path']
    with (OUT / 'run.jsonl').open('w') as f:
        for o in out:
            f.write(json.dumps(o) + '\n')
    s = dict(n=len(out), replay_certified=sum(o['replay']['result'] == 'certified' for o in out),
             answers={str(a): sum(o['replay']['answer'] is a for o in out) for a in (True, False, None)},
             clean_check_ok=sum(bool((o['clean_check'] or {}).get('verified')) for o in out),
             newly_distinct=sum(o['newly_distinct'] for o in out), variants=len(variants),
             variants_certified=sum(v['replay']['result'] == 'certified' for v in variants),
             variants_clean_ok=sum(bool((v['clean_check'] or {}).get('verified')) for v in variants),
             checker_tail=tail[-400:])
    (OUT / 'variants.json').write_text(json.dumps(variants, indent=1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
