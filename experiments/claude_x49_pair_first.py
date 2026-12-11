"""X49: pair-first oracle matching for near-closed holes (after X45).

X45: X24's perturbed adder siblings (PHP(128, 64), capacity 2) are SAT, but
the flipped literal leaves one hole with only a few feasible pigeon pairs;
X24's least-loaded matching never reaches them (one pigeon unplaced), and
CDCL needs 715-1,033 s.
Pair-first (X24's decomposition and augmenting placement, copied here so
X24 stays unchanged):
  1 probe   per hole, one seeded random 2-subset of its occupying literals
            (one CDCL call on the hole's component); holes whose probe is
            UNSAT are 'asymmetric'
  2 seed    per asymmetric hole: one CDCL call on its component plus
            "at least 2 occupying literals true" (for each literal, the
            clause of all the others; no auxiliaries) -> a feasible pair,
            pre-placed and locked
  3 place   the other pigeons as X24 (least-loaded, augmenting chains)
            over the remaining holes
Every model is checked by verifier/verify_model.py on the source bytes.
Inputs: X45's three (perturbed8 / 13 / 19, adder n = 64, seed 24024) plus
20 fresh one-literal perturbations (seed 49049) of X6's siblings: adder and
mto (X6's generator offers these two families; order / Sinz siblings do
not exist) at n = 32, 64, 5 each. Each in a cold process with RLIMIT_CPU =
10 s. Fresh instances not solved by pair-first get V89 CDCL with a 120 s
slice (truth where reachable); UNSAT ones must never yield a model.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x49_pair_first [panel]
('panel': addendum on X24's whole panel, 246 instances incl. its 4 UNSAT, vs X24's oracle.)
Written by Opus (Claude Opus 5.5) for todo.md task X49.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/x49-pair-first')
LIMIT = 10


def pair_first(cnf, stats, rng):
    import experiments.claude_w84_pigeon_orientation as W84
    import experiments.claude_x6_sat_siblings as X6
    fam = W84.pigeon_family(cnf)
    famset = {tuple(c) for c in fam}
    rest = [c for c in cnf if tuple(c) not in famset]
    parent = {}

    def find(v):
        while parent.setdefault(v, v) != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v
    for c in rest:
        for l in c[1:]:
            a, b = find(abs(c[0])), find(abs(l))
            if a != b:
                parent[a] = b
    comp = defaultdict(list)
    for c in rest:
        comp[find(abs(c[0]))].append(c)
    occ = defaultdict(list)
    for c in fam:
        for l in c:
            occ[find(abs(l))].append(l)
    pig_of = {l: p for p, c in enumerate(fam) for l in c}
    S, owner, models, cache, locked = defaultdict(set), {}, {}, {}, set()

    def feasible(h, lits):
        key = (h, frozenset(lits))
        if key not in cache:
            stats['oracle_calls'] += 1
            st, m = X6.cdcl(comp[h] + [(l,) if l in lits else (-l,) for l in occ[h]])
            cache[key] = m if st == 'SAT' else None
        return cache[key]
    for h in sorted(occ):                                   # 1 probe
        if feasible(h, set(rng.sample(occ[h], 2))) is None:
            stats['asymmetric'] += 1
            stats['oracle_calls'] += 1                      # 2 seed: at least two occupying literals
            atl2 = [tuple(x for x in occ[h] if x != l) for l in occ[h]]
            st, m = X6.cdcl(comp[h] + atl2)
            if st != 'SAT':
                stats['seed_failed'] += 1
                continue
            pair = [l for l in occ[h] if m.get(abs(l), False) == (l > 0)][:2]
            if len(pair) < 2 or any(owner.get(l) is not None for l in pair) \
                    or {pig_of[l] for l in pair} & {pig_of[l] for l in owner}:
                stats['seed_conflict'] += 1
                continue
            mm = feasible(h, set(pair))
            if mm is None:
                stats['seed_failed'] += 1
                continue
            for l in pair:
                S[h].add(l)
                owner[l] = pig_of[l]
            models[h] = mm
            locked.add(h)
    placed = set(owner.values())

    def place(p, seen):
        for l in sorted(fam[p], key=lambda x: len(S[find(abs(x))])):
            h = find(abs(l))
            if h in seen or h in locked:
                continue
            seen.add(h)
            m = feasible(h, S[h] | {l})
            if m is not None:
                S[h].add(l)
                owner[l] = p
                models[h] = m
                return True
            for l_q in list(S[h]):
                if feasible(h, (S[h] - {l_q}) | {l}) is None:
                    continue
                q = owner[l_q]
                S[h].discard(l_q)
                del owner[l_q]
                if place(q, seen):
                    S[h].add(l)
                    owner[l] = p
                    models[h] = feasible(h, S[h])
                    return True
                S[h].add(l_q)
                owner[l_q] = q
        return False
    for p in range(len(fam)):
        if p in placed:
            continue
        if not place(p, set()):
            stats['unplaced'] += 1
            return None
    model = {}
    for h in occ:
        m = models.get(h) or feasible(h, S[h])
        if m is None:
            return None
        model.update(m)
    for c in fam:
        for l in c:
            model.setdefault(abs(l), l < 0)
    return model


def instances():
    import experiments.claude_x24_oracle_matching as X24
    import experiments.claude_x6_sat_siblings as X6
    out = [(f'x45:{name}', cnf) for fam, n, name, cnf in X24.panel()
           if fam == 'adder' and n == 64 and name in ('perturbed8', 'perturbed13', 'perturbed19')]
    rng = random.Random(49049)
    for fam in ('adder', 'mto'):
        for n in (32, 64):
            raw = X6.sibling(fam, n)
            pig = X6.K * n
            for p in range(5):
                pert = list(raw)
                i = rng.randrange(pig, len(pert))
                c = list(pert[i])
                j = rng.randrange(len(c))
                c[j] = -c[j]
                pert[i] = tuple(c)
                out.append((f'fresh:{fam}_{n}_{p}', pert))
    return out


def worker(cnf_path, outdir, mode):
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT if mode == 'pair' else 130, (LIMIT if mode == 'pair' else 130) + 1))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st = Counter()
    t0 = time.process_time()
    if mode == 'pair':
        model = pair_first(cnf, st, random.Random(49))
        ans = 'SAT' if model is not None else None
    else:
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_v93_cdcl_slice as V93
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 120.0)
        except (V93.Slice, TimeoutError):
            r = None
        ans = r[0] if r else None
        model = r[1] if r and r[0] == 'SAT' else None
    out = dict(answer=ans, cpu=round(time.process_time() - t0, 2), **st)
    if model is not None:
        name = Path(cnf_path).stem
        p = Path(outdir) / f'{name}.model.json'
        p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                     true=sorted(v for v, b in model.items() if b))))
        out['checked'], out['reason'] = VM.verify(p)
    print(json.dumps(out), flush=True)


def call(path, d, mode):
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x49_pair_first', 'one', str(path), str(d), mode],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return ev[-1] if ev else dict(answer=None, result='timeout' if pr.returncode in (-24, -9) else 'error', stderr=pr.stderr[-200:])


def main():
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'files'
    d.mkdir(exist_ok=True)
    rows = []
    for name, cnf in instances():
        text = W6.dimacs([list(c) for c in cnf]).encode()
        stem = name.replace(':', '__')
        (d / f'{stem}.cnf').write_bytes(text)
        row = dict(instance=name, sha256=hashlib.sha256(text).hexdigest(), pair_first=call(d / f'{stem}.cnf', d, 'pair'))
        if row['pair_first'].get('answer') != 'SAT' or not row['pair_first'].get('checked'):
            row['cdcl120'] = call(d / f'{stem}.cnf', d, 'cdcl')
        rows.append(row)
        print(json.dumps(row), flush=True)
    pf = lambda r: r['pair_first'].get('answer') == 'SAT' and r['pair_first'].get('checked')
    s = dict(n=len(rows), pair_first_sat_checked=sum(pf(r) for r in rows),
             x45_solved=sum(pf(r) for r in rows if r['instance'].startswith('x45')),
             invalid_models=sum(r['pair_first'].get('answer') == 'SAT' and not r['pair_first'].get('checked') for r in rows),
             cdcl_sat=sum(r.get('cdcl120', {}).get('answer') == 'SAT' for r in rows),
             cdcl_unsat=sum(r.get('cdcl120', {}).get('answer') == 'UNSAT' for r in rows),
             unknown=sum(not pf(r) and r.get('cdcl120', {}).get('answer') not in ('SAT', 'UNSAT') for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


def panel_addendum():
    """Addendum: pair-first on X24's whole panel (246 instances, 4 UNSAT), against X24's oracle (cold 10 s each)."""
    import experiments.claude_w6_cold_union as W6
    import experiments.claude_x24_oracle_matching as X24
    from concurrent.futures import ThreadPoolExecutor
    x24 = {(r['family'], r['n'], r['instance']): r for r in json.load(open('experiments/results/x24-oracle-matching/run.json'))['rows']}
    d = OUT / 'files_panel'
    d.mkdir(parents=True, exist_ok=True)

    def one(t):
        fam, n, name, cnf = t
        stem = f'{fam}_{n}_{name}'
        (d / f'{stem}.cnf').write_bytes(W6.dimacs([list(c) for c in cnf]).encode())
        r = call(d / f'{stem}.cnf', d, 'pair')
        old = x24[(fam, n, name)]
        return dict(family=fam, n=n, instance=name, truth=old['truth'], x24_oracle=old['oracle'],
                    answer=r.get('answer'), checked=r.get('checked'), cpu=r.get('cpu'), asymmetric=r.get('asymmetric', 0),
                    unplaced=r.get('unplaced', 0), result=r.get('result'))
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(one, X24.panel()))
    ok = lambda r: r['answer'] == 'SAT' and r['checked']
    s = {}
    for fam in ('adder', 'mto'):
        for n in (16, 32, 64):
            g = [r for r in rows if r['family'] == fam and r['n'] == n]
            s[f'{fam}_{n}'] = dict(n=len(g), truth=dict(Counter(r['truth'] for r in g)), x24_oracle=sum(bool(r['x24_oracle']) for r in g),
                                   pair_first=sum(ok(r) for r in g), only_pair_first=sum(ok(r) and not r['x24_oracle'] for r in g),
                                   only_x24=sum(bool(r['x24_oracle']) and not ok(r) for r in g),
                                   cpu_max=max((r['cpu'] or 0) for r in g))
    s['invalid_models'] = sum(r['answer'] == 'SAT' and not r['checked'] for r in rows)
    s['unsat_with_model'] = sum(ok(r) and r['truth'] == 'UNSAT' for r in rows)
    s['unknown_now_sat'] = sum(ok(r) and r['truth'] == 'unknown' for r in rows)
    s['sat_missed'] = [f"{r['family']}_{r['n']}_{r['instance']}" for r in rows if r['truth'] == 'SAT' and not ok(r)]
    (OUT / 'panel.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'one':
        worker(*sys.argv[2:5])
    elif len(sys.argv) > 1 and sys.argv[1] == 'panel':
        panel_addendum()
    else:
        main()
