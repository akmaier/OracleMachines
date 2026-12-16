"""AB14 / AC11 (one shared result): the guarded chain recognizers in front of the frozen union, on a precommitted holdout.

Arms (one 10 s CPU clock per arm and source: RLIMIT is process-wide, so the guard's time counts against the union's):
  U   v7k23 (experiments.claude_x257_cdcl_first), unchanged
  G   front guard, then v7k23: parse once (verify_model.read_dimacs); AD6's AB1b (table chains) then AB2b (adder chains);
      on acceptance decide by AA16.decide / X150.decide and write the artifact (SAT: oracle-model-1; UNSAT: oracle-cert-1
      kind 'rup' with the lemma lines + empty clause as a DRAT-syntax proof file); on rejection run v7k23 in the same
      process (same clock)
Holdout (frozen in this module before any run; generators and seeds below):
  member_table    Y11.build(s, t, R), s = 2..5, t in (s, 2s), R as X150 (UNSAT: S_t + extras; SAT: minus one), clause
                  order shuffled (seed 'ab14:<s>:<t>:<tag>')                                        -- 16
  member_adder    AA5.adder_build(s, t, R), s in (2, 4, 6, 8), t in (4, 16), same R rule, shuffled    -- 16
  near_miss       for every 4th member: drop one clause / flip one literal / add one clause (seeded)   -- 24
  shuffled        every 4th member under AB3.signed_perm (signed permutation + shuffle)               -- 8
  sparse          every 4th member with its largest variable renamed to 10^9                          -- 8
  unrelated       120 W6 sources (seeded sample 'ab14:w6')
Decoys (AC11's 'tens of thousands of short decoys'): 20,000 random CNFs with 1-12 clauses of width 1-4 over IDs 1-40
(seeded), the guard only (AB1b + AB2b, in process): total and maximum failed work; no union run.
Every artifact is replayed by verifier v11 (which delegates 'rup' / models to the older verifiers). Reported: every
changed decision (U vs G) with its cause, per-group gains / losses, CPU on the complement (sources neither guard
accepts), and the decoys' failed work.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_ab14_guarded_union run W6DIR WORK
  python3 -m experiments.claude_ab14_guarded_union one CNF TRUTH OUTDIR NAME   (arm G worker)
Written by Opus (Claude Opus 5.5) for todo.md tasks AB14 and AC11.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/ab14-guarded-union')


def guard_worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import experiments.claude_aa16_fixed_scheme as AA16
    import experiments.claude_ad6_bounded_guards as AD6
    import experiments.claude_x150_adder_route as X150
    import verify_model as VM
    t0 = time.process_time()
    raw = Path(cnf_path).read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    for route, fn in (('guard_table', AD6.recognize_ab1b), ('guard_adder', AD6.recognize_ab2b)):
        rec = fn(cnf)
        say(attempt=route, result='fired' if rec else 'none', route_cpu=round(time.process_time() - t0, 3))
        if not rec:
            continue
        s, t, R = rec
        out = Path(outdir)
        (out / f'{name}.cnf').write_bytes(raw)
        if route == 'guard_table':
            v, ev, *_ = AA16.decide(s, t, R)
            if v == 'SAT':
                import experiments.claude_aa5_reachable_table as AA5
                _, _, _, S, links, _, _ = AA5.direct('table', s, t, R)
                x = lambda j, b: j * s + b + 1
                c = lambda j: (t + 1) * s + j
                w = min(S[-1] - set(R))
                model = {}
                for j in range(t, 0, -1):
                    vv, e, val = links[j][w]
                    model.update(val)
                    model[c(j)] = bool(e)
                    w = vv
                for b in range(s):
                    model.setdefault(x(0, b), False)
            else:
                lines = ev
        else:
            v, ev, _ = X150.decide(s, t, R)
            if v == 'SAT':
                model = ev
            else:
                lines = ev
        if v == 'SAT':
            (out / f'{name}.model.json').write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h,
                                                                    true=sorted(k for k, b in model.items() if b))))
        else:
            (out / f'{name}.proof').write_text(''.join(' '.join(map(str, ln)) + ' 0\n' for ln in list(lines) + [[]]))
            (out / f'{name}.cert.json').write_text(json.dumps(dict(format='oracle-cert-1', kind='rup', cnf_sha256=h, proof=f'{name}.proof')))
        say(final='certified', route=route, answer=v == 'SAT', sha256=h)
        return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def holdout(w6):
    import experiments.claude_aa5_reachable_table as AA5
    import experiments.claude_ab3_signed_recovery as AB3
    import experiments.claude_ac4_mixed_eval as E
    import experiments.claude_y11_recursive_rule as Y11
    items = []
    members = []
    for s in range(2, 6):
        for t in (s, 2 * s):
            St, Ru, Rs = E.end_sets(s, t)
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf = Y11.build(s, t, R)[0]
                members.append(('member_table', f'table_{s}_{t}_{tag}', random.Random(f'ab14:{s}:{t}:{tag}').sample(cnf, len(cnf)), tag == 'sat'))
    for s in (2, 4, 6, 8):
        for t in (4, 16):
            St, Ru, Rs = E.end_sets(s, t)
            for tag, R in (('unsat', Ru), ('sat', Rs)):
                cnf = AA5.adder_build(s, t, R)[0]
                members.append(('member_adder', f'adder_{s}_{t}_{tag}', random.Random(f'ab14:a:{s}:{t}:{tag}').sample(cnf, len(cnf)), tag == 'sat'))
    items += members
    for i, (g, sid, cnf, truth) in enumerate(members):
        if i % 4:
            continue
        rng = random.Random(f'ab14:nm:{sid}')
        drop = list(cnf)
        drop.pop(rng.randrange(len(drop)))
        flip = [list(c) for c in cnf]
        k = rng.randrange(len(flip))
        flip[k][0] = -flip[k][0]
        nv = max(abs(l) for c in cnf for l in c)
        add = list(cnf) + [tuple(rng.sample([v * rng.choice((1, -1)) for v in range(1, nv + 1)], 2))]
        items += [('near_miss', f'{sid}_drop', drop, None), ('near_miss', f'{sid}_flip', [tuple(c) for c in flip], None),
                  ('near_miss', f'{sid}_add', add, None)]
        items.append(('shuffled', f'{sid}_perm', AB3.signed_perm(cnf, f'ab14:perm:{sid}'), truth))
        items.append(('sparse', f'{sid}_sparse', [tuple((1 if l > 0 else -1) * (10 ** 9 if abs(l) == nv else abs(l)) for l in c) for c in cnf], truth))
    srcs = json.loads((Path(w6) / 'sources.json').read_text())
    for s in random.Random('ab14:w6').sample(srcs, 120):
        items.append(('unrelated', f"w6_{s['id']}", Path(w6) / 'src' / f"{s['id']}.cnf", s['truth']))
    return items


def call(mod, cnf, d, name):
    for q in Path(d).glob(f'{name}.*'):
        q.unlink()
    args = [sys.executable, '-W', 'ignore', '-m', mod, 'one', str(cnf), 'None', str(d), name]
    pr = subprocess.run(args, capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'final' in e), None)
    if fin:
        return dict(result=fin['final'], route=fin.get('route'), cpu=fin['cpu'], answer=fin.get('answer'))
    to = pr.returncode in (-24, -9, 152, 137)
    return dict(result='timeout' if to else 'error', route=None, cpu=10.0 if to else None, answer=None,
                stderr=None if to else pr.stderr[-200:])


def decoys():
    import experiments.claude_ad6_bounded_guards as AD6
    rng = random.Random('ab14:decoys')
    tot, mx, acc = 0.0, 0.0, 0
    for _ in range(20000):
        cnf = [tuple(rng.choice((1, -1)) * rng.randint(1, 40) for _ in range(rng.randint(1, 4))) for _ in range(rng.randint(1, 12))]
        t0 = time.process_time()
        a = AD6.recognize_ab1b(cnf) or AD6.recognize_ab2b(cnf)
        dt = time.process_time() - t0
        tot += dt
        mx = max(mx, dt)
        acc += a is not None
    return dict(n=20000, accepted=acc, total_cpu=round(tot, 3), max_cpu=round(mx, 6))


def run(w6, work):
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    work = Path(work)
    (work / 'src').mkdir(parents=True, exist_ok=True)
    (work / 'certs').mkdir(parents=True, exist_ok=True)
    rows = []
    import os
    load0 = os.getloadavg()
    for k, (group, sid, src, truth) in enumerate(holdout(w6)):
        if isinstance(src, Path):
            p = src
        else:
            nv = max(abs(l) for c in src for l in c)
            p = work / 'src' / f'{sid}.cnf'
            p.write_bytes((f'p cnf {nv} {len(src)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in src)).encode())
        row = dict(group=group, id=sid, truth=truth, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        arms = (('U', 'experiments.claude_x257_cdcl_first'), ('G', 'experiments.claude_ab14_guarded_union'))
        for a, mod in (arms if k % 2 == 0 else arms[::-1]):
            nm = f'{sid}__{a}'
            r = call(mod, p, work / 'certs', nm)
            if r['result'] == 'certified':
                r['replay'] = R.replay(work / 'certs', nm, verifier='verifier/verify_certificate_v11.py')
            row[a] = r
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    dec = decoys()
    summarize(rows, dec, [load0, os.getloadavg()])


def summarize(rows, dec, load):
    ok = lambda x: x['result'] == 'certified' and str(x.get('replay', '')).endswith('ok')
    s = dict(n=len(rows), load=load, decoys=dec, groups={})
    for g in sorted({r['group'] for r in rows}):
        rs = [r for r in rows if r['group'] == g]
        s['groups'][g] = dict(n=len(rs), U=sum(ok(r['U']) for r in rs), G=sum(ok(r['G']) for r in rs),
                              gains=[r['id'] for r in rs if ok(r['G']) and not ok(r['U'])],
                              losses=[r['id'] for r in rs if ok(r['U']) and not ok(r['G'])],
                              guard_routes=dict(Counter(r['G']['route'] for r in rs if str(r['G'].get('route', '')).startswith('guard'))))
    s['changed'] = [dict(id=r['id'], group=r['group'], U=[r['U']['result'], r['U']['route']], G=[r['G']['result'], r['G']['route']])
                    for r in rows if ok(r['U']) != ok(r['G']) or (ok(r['U']) and r['U'].get('answer') != r['G'].get('answer'))]
    comp = [r for r in rows if not str(r['G'].get('route', '')).startswith('guard')]
    s['complement'] = dict(n=len(comp), U_cpu=round(sum(r['U']['cpu'] or 10 for r in comp), 2), G_cpu=round(sum(r['G']['cpu'] or 10 for r in comp), 2),
                           U_decided=sum(ok(r['U']) for r in comp), G_decided=sum(ok(r['G']) for r in comp))
    s['replay_failures'] = [(r['id'], a) for r in rows for a in ('U', 'G') if r[a]['result'] == 'certified' and not ok(r[a])]
    s['wrong_answers'] = [(r['id'], a) for r in rows for a in ('U', 'G') if ok(r[a]) and r['truth'] is not None and r[a].get('answer') is not None and r[a]['answer'] != r['truth']]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items()}, indent=1)[:4000])


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'one':
        guard_worker(*sys.argv[2:6])
