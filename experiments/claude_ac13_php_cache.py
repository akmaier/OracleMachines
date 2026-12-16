"""AC13: can X253's five k = 3, n = 35 php_mix misses reuse a stored class proof, and when does paying for it break even?

Cache = X251's table format (one entry per (encoding, k = 3, m): plain hole, tree counter, CDCL + X54-trimmed proof, the
canonical order under 'first_largest'). Arms, each run as v7k23t (X251's worker) with the entry directory pointed at
the arm's own cache, one 10 s clock per source (the worker's own), sources processed in one fixed stream order:
  none      v7k23 (X257), no table
  warm      a copy of X251's full table (126 entries; built offline once: 166.8 s CPU, X251 build.json)
  cold      an empty cache; a missing entry is compiled on demand inside the source's clock (X251.build_one's recipe:
            CDCL + trim + RUP check + canonical order) when a hole's local clause count matches that encoding's hole
            size, and written to the cache (the write and every failed attempt are charged to the source that made
            them); the cache persists along the stream
  poisoned  a copy of the full table with every entry's proof truncated to its first 70 % of lines (the certificate
            check must then fail; a fallback may still decide; a certificate from a poisoned entry must never pass)
Stream (one order for every arm):
  A  permuted originals   X253's php_mix__3_35_0 .. 4 (hashes checked), then each again under a fresh X75.transform
                          (seed 'ac13:perm:<i>')
  B  new class mixtures   X231.build(35, i), i = 100 .. 104 (new per-hole encoding draws)
  C  unseen classes       X231.build(43, i), X231.build(45, i), i = 0, 1 (m outside the table's n = 21 .. 41)
Every certificate is replayed by verifier v11. Reported per arm: decisions by stream, cumulative CPU and cumulative
decided along the stream (break-even = the first position where cold's cumulative decided >= none's and stays), cache
writes and compile CPU (cold), failed attempts (poisoned), and false certificates (must be 0).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ac13_php_cache run X253WORK WORK
  python3 -m experiments.claude_ac13_php_cache one ARM CACHE CNF OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task AC13.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

OUT = Path('experiments/results/ac13-php-cache')
ARMS = ('none', 'warm', 'cold', 'poisoned')


def worker(arm, cache, cnf_path, outdir, name):
    sys.path.insert(0, 'verifier')
    if arm == 'none':
        import experiments.claude_x257_cdcl_first as X257
        return X257.worker(cnf_path, 'None', outdir, name)
    import experiments.claude_x251_php_table as X251
    X251.ENTRIES = Path(cache)
    X251.install()
    if arm == 'cold':
        import experiments.claude_x213_family_pre as X213
        import experiments.claude_x216_hole_table as X216
        import experiments.claude_x208_family_proof as X208
        ctx = {}
        lookup = X216.hole_entry

        def hole_entry(enc, k, m):
            f = Path(cache) / f'{enc}_{k}_{m}.json'
            if not f.exists() and k == 3 and ctx.get('L') is not None and X213.hole_size(enc, k, m) == ctx['L']:
                t0 = time.process_time()
                r = X251.build_one((enc, (m - 1) // 3))
                X251._T.pop(f'{enc}_{k}_{m}', None)
                with open(Path(cache) / 'writes.jsonl', 'a') as fh:
                    fh.write(json.dumps(dict(source=name, enc=enc, m=m, result=r.get('result'), cpu=round(time.process_time() - t0, 3))) + '\n')
            return lookup(enc, k, m)
        X216.hole_entry = hole_entry
        fc = X216.family_class

        def family_class(h, k):
            ctx['L'] = len(h['local'])
            return fc(h, k)
        X216.family_class = family_class
        X208.family_class = family_class

        def possible(holes, k, encs):                      # the gate: every hole has some encoding's hole size
            return all(any(X213.hole_size(e, k, len(h['lits'])) == len(h['local']) for e in X251.ENCS) for h in holes)
        X213.possible = possible
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, 'None', outdir, name)


def call(arm, cache, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    env = {k: v for k, v in os.environ.items() if k != 'X158_CACHE'}
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ac13_php_cache', 'one', arm, str(cache), str(cnf), str(d), name],
                        capture_output=True, text=True, env=env)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    att = [(e['attempt'], e.get('result'), e.get('route_cpu')) for e in ev if 'attempt' in e]
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], attempts=att)
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, attempts=att, stderr=None if to else pr.stderr[-300:])


def stream(x253work, work):
    import experiments.claude_x231_php3_frontier as X231
    import experiments.claude_x75_class_invariance as X75
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    ledger = {r['id']: r for r in map(json.loads, open('experiments/results/x253-heldout13/j3/run.jsonl'))}
    items = []

    def put(sid, cnf, st):
        nv = max(abs(l) for c in cnf for l in c)
        raw = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
        p = d / f'{sid}.cnf'
        p.write_bytes(raw)
        items.append(dict(id=sid, stream=st, path=str(p), sha256=hashlib.sha256(raw).hexdigest()))
    for i in range(5):
        sid = f'php_mix__3_35_{i}'
        p = Path(x253work) / 'src' / f'{sid}.cnf'
        raw = p.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == ledger[sid]['sha256']
        items.append(dict(id=sid, stream='A', path=str(p), sha256=ledger[sid]['sha256']))
    for i in range(5):
        cnf = [tuple(c) for c in VM.read_dimacs((Path(x253work) / 'src' / f'php_mix__3_35_{i}.cnf').read_bytes())]
        put(f'perm_3_35_{i}', X75.transform(cnf, f'ac13:perm:{i}'), 'A')
    for i in range(100, 105):
        put(f'mix_3_35_{i}', X231.build(35, i), 'B')
    for n in (43, 45):
        for i in range(2):
            put(f'unseen_3_{n}_{i}', X231.build(n, i), 'C')
    return items


def run(x253work, work):
    import experiments.claude_x207_replay_v8 as R
    import experiments.claude_x251_php_table as X251
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    items = stream(x253work, work)
    caches = {}
    for arm in ARMS:
        c = work / f'cache_{arm}'
        if c.exists():
            shutil.rmtree(c)
        c.mkdir(parents=True)
        if arm in ('warm', 'poisoned'):
            for f in X251.ENTRIES.glob('*.json'):
                F = json.loads(f.read_text())
                if arm == 'poisoned':
                    F['proof'] = F['proof'][:int(0.7 * len(F['proof']))]
                (c / f.name).write_text(json.dumps(F))
        caches[arm] = c
    certs = work / 'certs'
    certs.mkdir(parents=True, exist_ok=True)

    def run_arm(arm):
        out = []
        for it in items:
            nm = f"{it['id']}__{arm}"
            r = call(arm, caches[arm], it['path'], certs, nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, nm, verifier='verifier/verify_certificate_v11.py')
            out.append(dict(it, arm=arm, **r))
            print(json.dumps(out[-1]), flush=True)
        return out
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(run_arm, ARMS))
    rows = [r for arm_rows in res for r in arm_rows]
    writes = [json.loads(l) for l in open(caches['cold'] / 'writes.jsonl')] if (caches['cold'] / 'writes.jsonl').exists() else []
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'cold_writes.jsonl').write_text(''.join(json.dumps(w) + '\n' for w in writes))
    summarize(rows, writes)


def summarize(rows, writes):
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    s = dict(arms={})
    ids = [r['id'] for r in rows if r['arm'] == 'none']
    for arm in ARMS:
        rs = {r['id']: r for r in rows if r['arm'] == arm}
        cum, cd, curve = 0.0, 0, []
        for i in ids:
            cum += rs[i]['cpu'] or 10.0
            cd += ok(rs[i])
            curve.append([cd, round(cum, 1)])
        s['arms'][arm] = dict(decided={st: sum(ok(rs[i]) for i in ids if rs[i]['stream'] == st) for st in 'ABC'},
                              decided_total=cd, cpu_total=round(cum, 1), curve=curve,
                              routes=sorted({rs[i]['route'] for i in ids if ok(rs[i])} - {None}),
                              false_certificates=sum(1 for i in ids if rs[i]['result'] == 'certified' and not ok(rs[i])))
    none = s['arms']['none']['curve']
    for arm in ('warm', 'cold', 'poisoned'):
        c = s['arms'][arm]['curve']
        be = next((k + 1 for k in range(len(c)) if all(c[j][0] >= none[j][0] for j in range(k, len(c))) and c[k][0] > 0), None)
        s['arms'][arm]['break_even_position'] = be
    s['cold_cache'] = dict(writes=len(writes), ok=sum(w['result'] == 'ok' for w in writes), compile_cpu=round(sum(w['cpu'] for w in writes), 2),
                           by_source={})
    for w in writes:
        s['cold_cache']['by_source'].setdefault(w['source'].split('__')[0], []).append(f"{w['enc']}:{w['m']}:{w['cpu']}")
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({a: {k: v for k, v in x.items() if k != 'curve'} for a, x in s['arms'].items()}, indent=1))
    print(json.dumps({k: v for k, v in s['cold_cache'].items() if k != 'by_source'}))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:7])
    elif sys.argv[1] == 'summarize':
        summarize([json.loads(l) for l in open(OUT / 'run.jsonl')],
                  [json.loads(l) for l in open(OUT / 'cold_writes.jsonl')] if (OUT / 'cold_writes.jsonl').exists() else [])
