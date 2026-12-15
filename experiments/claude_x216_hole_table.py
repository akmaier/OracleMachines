"""X216: stored hole proofs for the encodings without an explicit family certificate (commander, bubble, totalizer).

X208 / X213: family proofs exist only for order / sinz / adder (X31 / W42 / W112 through X46.certificate); renamed
commander / bubble / totalizer wphp at n = 64 / 96 stay uncertified (X199 / X202 / X211 residuals).
Table: for enc in (commander, bubble, totalizer), k in 2..4, n in (48, 64, 96), m = k n + 1: the plain hole is built with
the generators' encoding function (V72.ENC / V62.ENC) over inputs 1..m (fresh variables above m), its tree-counter
problem (local + verify_certificate.tree_at_least(lits, k + 1, top)) refuted once offline by V89 CDCL and trimmed by X54;
stored as an entry of X208's family-hole shape (lits0, local0, top0, counter 'tree', proof, c) in
experiments/results/x216-hole-table/table.json and split into one file per entry (entries/<enc>_<k>_<m>.json), so a
lookup reads only its entry. A first version loaded the whole 46 MB table per worker (4-6 s) and lost to v7jF2.
hole_entry(enc, k, m): X208.family_hole for order / sinz / adder, the table for the others.
family_class: X208's, over ENCS = (order, sinz, adder, commander, bubble, totalizer) with hole_entry.
v7jT = X213's v7jF2 with PRE_ENCS = (order, sinz, commander, bubble, totalizer) and this family_class installed (the
pre-route's detection uses X213.hole_size, which covers all five).
Measured: the table's size and build cost; v7jT vs v7jF2 on the renamed commander / bubble / totalizer wphp sources of
X199 / X191 / X202 / X211 (and X199's plain ones), 10 s CPU, X207's v8 replay.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x216_hole_table build
  python3 -m experiments.claude_x216_hole_table run X199WORK X191WORK X202WORK X211WORK WORK
  python3 -m experiments.claude_x216_hole_table one CNF TRUTH OUTDIR NAME   (v7jT worker)
Written by Opus (Claude Opus 5.5) for todo.md task X216.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import time

OUT = Path('experiments/results/x216-hole-table')
TABLE = OUT / 'table.json'
TABLE_ENCS = ('commander', 'bubble', 'totalizer')
ENCS = ('order', 'sinz', 'adder') + TABLE_ENCS
_TAB = None


def build():
    sys.path.insert(0, 'verifier')
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import experiments.claude_x54_trimmed_hole_proof as X54
    import verify_certificate as V1
    OUT.mkdir(parents=True, exist_ok=True)
    tab, log = {}, []
    for enc in TABLE_ENCS:
        fn = V72.ENC.get(enc) or V62.ENC.get(enc)
        for k in (2, 3, 4):
            for n in (48, 64, 96):
                m = k * n + 1
                fresh = V62.Fresh(m)
                lits = list(range(1, m + 1))
                local = [list(c) for c in fn(lits, k, fresh) if c]
                top = max([abs(l) for c in local for l in c] + lits)
                prob = [tuple(c) for c in V1.normalize(local + V1.tree_at_least(lits, k + 1, top))]
                t0 = time.process_time()
                try:
                    r = V93.run_slice(lambda: V89.cdcl(prob, Counter()), 300.0)
                except (V93.Slice, TimeoutError):
                    r = None
                if not r or r[0] != 'UNSAT':
                    log.append(dict(enc=enc, k=k, n=n, m=m, result='no proof', cpu=round(time.process_time() - t0, 2)))
                    print(json.dumps(log[-1]), flush=True)
                    continue
                proof = X54.trim(prob, [list(c) for c in r[1]])
                ok, why = V1.check_rup(V1.normalize(prob), proof)
                cpu = round(time.process_time() - t0, 2)
                log.append(dict(enc=enc, k=k, n=n, m=m, result='ok' if ok else f'rejected {why}', cpu=cpu, local=len(local), lines=len(proof)))
                print(json.dumps(log[-1]), flush=True)
                if ok:
                    tab[f'{enc}:{k}:{m}'] = dict(lits0=lits, local0=local, top0=top, counter='tree', proof=proof, c=k, canon=None)
    TABLE.write_text(json.dumps(tab))
    (OUT / 'build.json').write_text(json.dumps(dict(entries=len(tab), log=log, table_bytes=TABLE.stat().st_size), indent=1))
    print(json.dumps(dict(entries=len(tab), table_bytes=TABLE.stat().st_size, cpu_total=round(sum(x['cpu'] for x in log), 1))))


ENTRIES = OUT / 'entries'                                  # one file per (enc, k, m): a lookup reads only its entry


def split_table():
    ENTRIES.mkdir(parents=True, exist_ok=True)
    for key, e in json.loads(TABLE.read_text()).items():
        (ENTRIES / (key.replace(':', '_') + '.json')).write_text(json.dumps(e))


def hole_entry(enc, k, m):
    global _TAB
    import experiments.claude_x208_family_proof as X208
    if enc not in TABLE_ENCS:
        return X208.family_hole(enc, k, m)
    if _TAB is None:
        _TAB = {}
    key = f'{enc}_{k}_{m}'
    if key not in _TAB:
        f = ENTRIES / f'{key}.json'
        _TAB[key] = json.loads(f.read_text()) if f.exists() else None
    return _TAB[key]


def family_class(h, k):
    """X208.family_class over ENCS (the explicit families and the stored-table encodings)."""
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x103_target_cells as X87
    import experiments.claude_x206_hole_transport as X206
    m = len(h['lits'])
    hc = None
    for enc in ENCS:
        F = hole_entry(enc, k, m)
        if F is None or len(F['local0']) != len(h['local']) or F['c'] != k:
            continue
        if hc is None:
            a, b = X87.order_hole(h['lits'], h['local'], Counter(), set())
            hc = dict(lits=list(a), local=[list(c) for c in b])
        lits0c, local0c = X208.family_canon(F)
        pig_of = {l: i for i, l in enumerate(lits0c)} | {l: i for i, l in enumerate(hc['lits'])}
        r = X206.transport(lits0c, local0c, hc, pig_of)
        if r is None:
            continue
        f = {}
        for a, b in zip(lits0c, r[0]):
            f[a], f[-a] = b, -b
        for c0, c1 in zip(local0c, r[1]):
            for a, b in zip(c0, c1):
                f[a], f[-a] = b, -b
        top = max([abs(l) for c in h['local'] for l in c] + [abs(l) for l in h['lits']])
        sh = lambda l: l + X208.OFFSET if l > 0 else l - X208.OFFSET

        def mp(l):
            v = abs(l)
            if v > F['top0']:
                return (v - F['top0'] + top) * (1 if l > 0 else -1)
            return f[sh(l)]
        try:
            lits = [mp(l) for l in F['lits0']]
            proof = [[mp(l) for l in ln] for ln in F['proof']]
        except KeyError:
            continue
        X208.STATS[f'family_{enc}'] += 1
        return dict(lits=lits, counter=F['counter'], proof=proof)
    X208.STATS['cdcl'] += 1
    return None


def install():
    import experiments.claude_x208_family_proof as X208
    import experiments.claude_x213_family_pre as X213
    X208.family_class = family_class
    X213.PRE_ENCS = ('order', 'sinz') + TABLE_ENCS


def worker(cnf_path, truth, outdir, name):
    import experiments.claude_x213_family_pre as X213
    install()
    X213.worker(cnf_path, truth, outdir, name)



def run(x199work, x191work, x202work, x211work, work):
    import experiments.claude_x125_policy_v7i as V7J
    import experiments.claude_x207_replay_v8 as R
    OUT.mkdir(parents=True, exist_ok=True)
    pick = lambda rid: any(e in rid for e in TABLE_ENCS)
    items = []
    for tag, wd, res, cond in (('x199', x199work, 'experiments/results/x199-wphp-stages/run.jsonl', lambda r: pick(r['id'])),
                               ('x191', x191work, 'experiments/results/x191-tree-decline/run.jsonl', lambda r: r['id'].startswith('fresh') and pick(r['id'])),
                               ('x202', x202work, 'experiments/results/x202-heldout3/run.jsonl', lambda r: r.get('family') == 'wphp' and pick(r['id'])),
                               ('x211', x211work, 'experiments/results/x211-heldout4/run.jsonl', lambda r: r.get('family') == 'wphp' and pick(r['id']))):
        for r in map(json.loads, open(res)):
            if cond(r):
                p_ = Path(wd) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p_.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(id=f"{tag}_{r['id']}", path=str(p_), sat='_sat_' in r['id'] or r.get('sat') is True or r.get('truth') is True))
    certs = Path(work) / 'certs'
    certs.mkdir(parents=True, exist_ok=True)
    arms = {'v7jT': 'experiments.claude_x216_hole_table', 'v7jF2': 'experiments.claude_x213_family_pre'}

    def pair(t):
        i, it = t
        row = dict(it)
        for a in (('v7jT', 'v7jF2') if i % 2 == 0 else ('v7jF2', 'v7jT')):
            r = V7J.call_full(arms[a], Path(it['path']), 'None', certs, f"{it['id']}__{a}")
            if r['result'] == 'certified':
                r['replay'] = R.replay(certs, f"{it['id']}__{a}")
            r['stages'] = r.pop('attempts')
            row[a] = r
        return row
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(pair, enumerate(items)))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    s = dict(n=len(rows), certified={a: sum(ok(r, a) for r in rows) for a in arms},
             v7jT_only=[r['id'] for r in rows if ok(r, 'v7jT') and not ok(r, 'v7jF2')], v7jF2_only=[r['id'] for r in rows if ok(r, 'v7jF2') and not ok(r, 'v7jT')],
             family_shape={a: sum(r[a]['route'] == 'family_shape' for r in rows if ok(r, a)) for a in arms},
             wrong=sum(ok(r, a) and str(r[a].get('replay', '')).startswith('cert') == r['sat'] for r in rows for a in arms),
             replay_failures=[(r['id'], a) for r in rows for a in arms if ok(r, a) and not str(r[a].get('replay', '')).endswith('ok')],
             table={r['id']: {a: (r[a]['result'], r[a]['route'], r[a]['cpu']) for a in arms} for r in rows})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'table'}, indent=1))

if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build()
        split_table()
    elif sys.argv[1] == 'split':
        split_table()
    elif sys.argv[1] == 'run':
        run(*sys.argv[2:7])
    else:
        worker(*sys.argv[2:6])
