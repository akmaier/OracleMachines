"""X175: v7k11 = v7k6 with the class-proof cache inside its shape route (no pre-check, no separate slice).

X171: placing the class-cache route (and its holes + split pre-check) in front of v7k6 lost 4 stable W6 certifications.
v7k11 keeps v7k6's routes, order and slices exactly (X153's worker: AA17's size-gated probSAT + X145's ordering wrapper)
and only replaces X73.construct, the function v7k6's shape / tree routes call to prove each shape class, by a cached
version (arm 'tree' as used by the shape route; any other arm falls through to X73's own code):
  per class (representative h0, form f = repr(canon_signed(h0))):
    hit   the stored proof is transported to h0 (X152's mapping: canonical index and sign, totalizer offset)
    miss  V89 CDCL on the tree-counter problem (as X73); the raw refutation is written at once, then X54's trim, then
          the trimmed proof (X164's write-through cache, X168's raw-then-trimmed order)
The cache directory comes from the environment variable X158_CACHE; without it v7k11 is v7k6. The certificate is then
built and verified by v7k6's own code (v4), so a stored proof is only ever used inside a verified certificate.
Runs:
  w6      v7k11 vs v7j on all 3,500 W6 sources with AA1 / X171's harness (a fresh cache per source and arm)
  stream  v7k11 vs v7k6 on X168's frozen stream (S1 / S2, k = 3, n = 48 / 56, base + 9 renamings, 4 W6), each arm
          sequentially with its own empty cache (v7k6 ignores it)
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x175_v7k11 stream X168PANEL
  python3 -m experiments.claude_x175_v7k11 w6 W6DIR WORK
  python3 -m experiments.claude_x175_v7k11 one CNF TRUTH OUTDIR NAME   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X175.
"""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

OUT = Path('experiments/results/x175-v7k11')


def install_cache():
    cdir = os.environ.get('X158_CACHE')
    if not cdir:
        return
    import experiments.claude_x73_counter_choice as X73
    import experiments.claude_x164_disk_cache_eager as X164
    orig = X73.construct
    cd = Path(cdir)
    cd.mkdir(parents=True, exist_ok=True)
    pf = cd / 'pre_forms.json'
    pre = set(json.loads(pf.read_text())) if pf.exists() else set()
    classes = X164.WriteThrough(cd, pre)
    for p in cd.glob('class_*.json'):
        e = json.loads(p.read_text())
        classes.store(e['form'], e['entry'])

    def construct(cnf, arm):
        if arm != 'tree':
            return orig(cnf, arm)
        from collections import defaultdict
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_x152_class_proof_transport as X152
        import experiments.claude_x54_trimmed_hole_proof as X54
        import experiments.claude_x60_shape_classes as X60
        import verify_certificate as V1
        import verify_certificate_v4 as V4
        fam, holes = X60.holes_of(cnf)
        m, n = len(fam), len(holes)
        if n < 2 or (m - 1) % n:
            return None, dict(stage='structure')
        k = (m - 1) // n
        cls = defaultdict(list)
        for i, h in enumerate(holes):
            cls[V4.canon_signed(h['lits'], h['local'])].append(i)
        out, lines, hits = [None] * n, 0, 0
        for form, members in cls.items():
            c0 = members[0]
            h0 = holes[c0]
            top = max([abs(l) for c in h0['local'] for l in c] + [abs(l) for l in h0['lits']])
            f = repr(form)
            b = classes.get(f)
            if b is None:
                p = [tuple(c) for c in V1.normalize(h0['local'] + V1.tree_at_least(list(h0['lits']), k + 1, top))]
                r = V89.cdcl(p, Counter())
                if r[0] != 'UNSAT':
                    return None, dict(stage='class_sat')
                raw = [list(c) for c in r[1]]
                classes[f] = dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=raw, trimmed=False)
                proof = X54.trim(p, raw)
                classes[f] = b = dict(lits=list(h0['lits']), local=[list(c) for c in h0['local']], top=top, proof=proof, trimmed=True)
            else:
                hits += 1
            bi, bs = X152.canon_map(b['lits'], b['local'])
            ri, rs = X152.canon_map(h0['lits'], h0['local'])
            inv_r = {i: v for v, i in ri.items()}

            def mp(l, b=b, bi=bi, bs=bs, inv_r=inv_r, rs=rs, top=top):
                v = abs(l)
                if v > b['top']:
                    return (top + (v - b['top'])) * (1 if l > 0 else -1)
                w = inv_r[bi[v]]
                return w * rs[w] * bs[v] * (1 if l > 0 else -1)
            proof = [[mp(l) for l in line] for line in b['proof']]
            lines += len(proof)
            out[c0] = dict(lits=h0['lits'], c=k, local=h0['local'], counter='tree', proof=proof)
            for i in members[1:]:
                out[i] = dict(lits=holes[i]['lits'], c=k, local=holes[i]['local'], counter='tree', ref=c0, signed=True)
        return dict(kind='capacity_hall', pigeons=[list(c) for c in fam], holes=out), dict(classes=len(cls), chosen=dict(tree=len(cls)),
                                                                                           proof_lines=lines, cache_hits=hits)
    X73.construct = construct


def worker(cnf_path, truth, outdir, name):
    sys.path.insert(0, 'verifier')
    install_cache()
    import experiments.claude_x153_v7k6_portfolio as X153
    X153.worker(cnf_path, truth, outdir, name)


def stream(panel):
    import experiments.claude_x125_policy_v7i as V7J
    OUT.mkdir(parents=True, exist_ok=True)
    panel = Path(panel)
    items = json.loads((panel / 'sources.json').read_text())
    res = {}
    for arm, mod in (('v7k6', 'experiments.claude_x153_v7k6_portfolio'), ('v7k11', 'experiments.claude_x175_v7k11')):
        cache = panel / f'cache_x175_{arm}'
        if cache.exists():
            shutil.rmtree(cache)
        os.environ['X158_CACHE'] = str(cache)
        (panel / f'certs_x175_{arm}').mkdir(exist_ok=True)
        res[arm] = []
        for it in items:
            r = V7J.call_full(mod, panel / 'src' / f"{it['id']}.cnf", 'None', panel / f'certs_x175_{arm}', f"{it['id']}__{arm}")
            res[arm].append(r)
            print(arm, it['id'], json.dumps((r['result'], r['route'], r['cpu'])), flush=True)
    rows = [dict(it, v7k6=a, v7k11=b) for it, a, b in zip(items, res['v7k6'], res['v7k11'])]
    (OUT / 'stream.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ok = lambda r, a: r[a]['result'] == 'certified'
    mix = [r for r in rows if r['kind'] == 'mix']
    s = dict(n=len(rows), v7k11=sum(ok(r, 'v7k11') for r in rows), v7k6=sum(ok(r, 'v7k6') for r in rows),
             v7k11_only=[r['id'] for r in rows if ok(r, 'v7k11') and not ok(r, 'v7k6')], v7k6_only=[r['id'] for r in rows if ok(r, 'v7k6') and not ok(r, 'v7k11')],
             by_n={n: dict(v7k11=sum(ok(r, 'v7k11') for r in mix if r['n'] == n), v7k6=sum(ok(r, 'v7k6') for r in mix if r['n'] == n)) for n in sorted({r['n'] for r in mix})},
             w6=dict(v7k11=sum(ok(r, 'v7k11') for r in rows if r['kind'] == 'w6'), v7k6=sum(ok(r, 'v7k6') for r in rows if r['kind'] == 'w6')),
             rejected_or_error={a: sum(r[a]['result'] in ('rejected', 'error', 'wrong') for r in rows) for a in ('v7k11', 'v7k6')},
             x168_v7k10=sum(json.loads(l)['v7k10']['result'] == 'certified' for l in open('experiments/results/x168-v7k10-seed/run.jsonl')))
    (OUT / 'stream.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'stream':
        stream(sys.argv[2])
    elif sys.argv[1] == 'w6':
        subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x175_w6', sys.argv[2], sys.argv[3]], check=True)
    else:
        worker(*sys.argv[2:6])
