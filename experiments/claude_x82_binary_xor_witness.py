"""X82: a witness for X26's amo_binary_xor sources (SAT witness, after X67 / X74 / X85).

amo_binary_xor_1_64 (original and renamed) is open under every policy
(X59, v2, v3). Structure: tight PHP(n, n), k = 1; each hole's at-most-one is
W68's binary_xor (pigeon i in the hole forces, for each bit j, a pair
(y1, y2) to y1 xor y2 = bit_j(i)); SAT (any perfect matching plus the XOR
bits). Measured here, each in a cold process:
  cdcl     V89 CDCL on the raw and on the normalized clause order (X78),
           RLIMIT_CPU = 600 s
  pair     X53 pair-first, seed 'pair' and seed 'any', RLIMIT_CPU = 60 s
  gate     X85's v3 worker with X57.sat_shape relaxed in-process from
           "count >= L + 1 clauses of the longest length L" to ">= L" (tight
           k = 1 pigeon sets), RLIMIT_CPU = 10 s (the one clock)
Every model is checked by verifier/verify_model.py on the source bytes.
Inputs: X26's six amo_binary_xor sources (n = 16, 32, 64; original and
renamed), bytes unchanged; 'gate' also on all 78 X26 sources paired with
v3 (interleaved) to see side effects.

Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x82_binary_xor_witness X26DIR
Written by Opus (Claude Opus 5.5) for todo.md task X82.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x82-binary-xor-witness')
XOR = ('00036', '00037', '00038', '00039', '00040', '00041')


def solo(arm, cnf_path, outdir):
    resource.setrlimit(resource.RLIMIT_CPU, (600, 601) if arm.startswith('cdcl') else (60, 61))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x53_pair_first_revise as X53
    from experiments.cnf_occurrence_elimination import physical_normalize
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    t0 = time.process_time()
    w = Counter()
    if arm == 'cdcl_raw':
        st, model = V89.cdcl(cnf, w)
    elif arm == 'cdcl_norm':
        st, model = V89.cdcl([tuple(c) for c in physical_normalize(cnf, Counter())], w)
    else:
        X53.SEED_MODE = arm.split('_')[1]
        model = X53.solve(cnf, w, random.Random(57))
        st = 'SAT' if model else None
    solve = round(time.process_time() - t0, 3)
    ok = None
    if st == 'SAT':
        p = Path(outdir) / f'{Path(cnf_path).stem}__{arm}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                     true=sorted(v for v, b in model.items() if b))))
        (Path(outdir) / f'{Path(cnf_path).stem}__{arm}.cnf').write_bytes(raw)
        ok, why = VM.verify(p)
    print(json.dumps(dict(arm=arm, answer=st, checked=ok, solve_cpu=solve, work={k: v for k, v in w.items() if isinstance(v, int)},
                          cpu=round(time.process_time(), 3))), flush=True)


def gate_worker(cnf_path, truth, outdir, name):
    import experiments.claude_x57_pair_first_route as X57
    import experiments.claude_x85_policy_v3 as X85

    def sat_shape(cnf):
        cnt = Counter(len(c) for c in cnf)
        cand = [L for L, c in cnt.items() if L >= 2 and c >= L]
        if not cand:
            return False
        L = max(cand)
        return cnt[L] % L == 0 and 1 <= cnt[L] // L <= 8
    X57.sat_shape = sat_shape
    X85.worker(cnf_path, truth, outdir, name)


def run(cmd):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x82_binary_xor_witness'] + cmd, capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev, pr.returncode


def gate(pdir, sid, truth):
    d = Path(pdir) / 'certs_x82'
    name = f'{sid}__gate'
    for p in d.glob(f'{name}.*'):
        p.unlink()
    ev, rc = run(['gate', str(Path(pdir) / 'src' / f'{sid}.cnf'), str(truth), str(d), name])
    fin = next((e for e in ev if 'final' in e), None)
    shape = next((e.get('result') for e in ev if e.get('attempt') == 'sat_shape'), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], sat_shape=shape)
    return dict(result='timeout' if rc in (-24, -9, 152, 137) else 'error', route=None, cpu=10.0, sat_shape=shape)


def main(pdir):
    import experiments.claude_u1_union as U
    import experiments.claude_x85_policy_v3 as X85
    for f, hh in json.loads(X85.MANIFEST.read_text())['files'].items():
        assert U.file_hash(f) == hh, f'{f} changed after v3 was frozen'
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(pdir) / 'certs_x82'
    d.mkdir(exist_ok=True)
    srcs = json.loads((Path(pdir) / 'sources.json').read_text())
    name = {s['id']: s['name'] for s in srcs}

    def solo_row(t):
        sid, arm = t
        ev, rc = run(['solo', arm, str(Path(pdir) / 'src' / f'{sid}.cnf'), str(d)])
        r = ev[-1] if ev else dict(arm=arm, answer=None, checked=None, solve_cpu=600.0 if arm.startswith('cdcl') else 60.0,
                                   result='timeout' if rc in (-24, -9, 152, 137) else f'error {rc}')
        return dict(id=sid, name=name[sid], **r)
    jobs = [(sid, arm) for sid in XOR for arm in ('pair_pair', 'pair_any', 'cdcl_raw', 'cdcl_norm')]
    with ThreadPoolExecutor(4) as ex:
        solos = list(ex.map(solo_row, jobs))
    for r in solos:
        print(json.dumps(r), flush=True)

    def pair(t):
        i, s = t
        truth = s.get('truth')
        res = {}
        for a in (('gate', 'v3') if i % 2 == 0 else ('v3', 'gate')):
            if a == 'gate':
                res[a] = gate(pdir, s['id'], truth)
            else:
                x = X85.one_x85(pdir, dict(id=s['id'], truth=truth))
                res[a] = dict(result=x['result'], route=x['route'], cpu=x['cpu'])
        return dict(id=s['id'], name=s['name'], group=s.get('group'), **res)
    with ThreadPoolExecutor(3) as ex:
        paired = list(ex.map(pair, enumerate(srcs)))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(solo={f"{r['name']}/{r['arm']}": dict(answer=r.get('answer'), checked=r.get('checked'), cpu=r.get('solve_cpu')) for r in solos},
             paired=dict(n=len(paired), gate=sum(ok(r, 'gate') for r in paired), v3=sum(ok(r, 'v3') for r in paired),
                         gate_only=[r['name'] for r in paired if ok(r, 'gate') and not ok(r, 'v3')],
                         v3_only=[r['name'] for r in paired if ok(r, 'v3') and not ok(r, 'gate')],
                         sat_shape_newly_passed=[r['name'] for r in paired if r['gate'].get('sat_shape') == 'passed'],
                         wrong=sum(r[a]['result'] == 'wrong' for r in paired for a in ('gate', 'v3'))))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, solo=solos, paired=paired), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'solo':
        solo(*sys.argv[2:5])
    elif sys.argv[1] == 'gate':
        gate_worker(*sys.argv[2:6])
    else:
        main(sys.argv[1])
