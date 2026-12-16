"""AF12: v7k25 = v7k23 with today's new routes as pre-routes; paired with v7k23 on X253 and all of W6 (quiet host).

Pre-routes, inside the worker's one 10 s CPU clock (RLIMIT set first); every artifact is verified by verifier v11's
replay (route-only convention, AE6 / AE11), and SAT models are additionally checked in-process when the CNF is parsed:
  gate        a line of >= 300 bytes (AE6); if none, v7k23 runs at once
  ordering    AE11.route (X222.fast_detect on long + binary lines): an ordering certificate (oracle-cert-10)
  drop_pred   AD2.selective: a model
  structure   parse once (verify_model.read_dimacs); pigeons / holes by X60.holes_of, AE3's positive-family fallback
  matching    AE3's capacity matching + per-hole CDCL (SAT); kept only if the model satisfies every parsed clause
  totalizer   if pigeons > k * holes (k = pigeons // holes): AF11's linear tree recovery on every hole; if every hole
              yields a balanced tree, AD3's proof on hole 0 and tree-ordered signed references (oracle-cert-4)
  hall        if <= 8 holes: AE5.hall's capacity / Hall-set certificate (oracle-cert-4, CDCL capacity proofs)
  otherwise   v7k23 unchanged in the same process (pre-route CPU charged to the source)
Panel: X253's 208 sources and W6's 3,500, arms alternating per source, three sources at a time, v11 replay.
Reported: every changed decision with routes and CPU, pre-route hits and their CPU on non-members, host load.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_af12_v7k25 run X253WORK W6DIR WORK
  python3 -m experiments.claude_af12_v7k25 one CNF TRUTH OUTDIR NAME
Written by Opus (Claude Opus 5.5) for todo.md task AF12.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import time

OUT = Path('experiments/results/af12-v7k25')
ARMS = {'v7k25': 'experiments.claude_af12_v7k25', 'v7k23': 'experiments.claude_x257_cdcl_first'}


def _write(outdir, name, raw, suffix, obj):
    out = Path(outdir)
    (out / f'{name}.cnf').write_bytes(raw)
    (out / f'{name}.{suffix}.json').write_text(json.dumps(obj))


def worker(cnf_path, truth, outdir, name):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    raw = Path(cnf_path).read_bytes()
    say = lambda **kw: print(json.dumps(dict(kw, cpu=round(time.process_time(), 3))), flush=True)
    h = hashlib.sha256(raw).hexdigest()
    if re.search(rb'^[^\n]{300,}$', raw, re.M) is not None:
        import experiments.claude_ae11_streaming_ordering as AE11
        cert, _ = AE11.route(raw)
        say(attempt='ordering', result='cert' if cert else 'none')
        if cert:
            _write(outdir, name, raw, 'cert', dict(cert, format='oracle-cert-10'))
            say(final='certified', route='ordering_stream', answer=False, sha256=h)
            return
        import experiments.claude_ad2_dropped_pred_model as AD2
        model, _ = AD2.selective(raw)
        say(attempt='drop_pred', result='model' if model else 'none')
        if model:
            _write(outdir, name, raw, 'model', dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b)))
            say(final='certified', route='drop_pred_selective', answer=True, sha256=h)
            return
        r = structural(raw, h, outdir, name, say)
        if r:
            return
    import experiments.claude_x257_cdcl_first as X257
    X257.worker(cnf_path, truth, outdir, name)


def structural(raw, h, outdir, name, say):
    import verify_model as VM
    import experiments.claude_ae3_matching_models as AE3
    model, st, cnf, why = AE3.route(raw)
    if model is not None and all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf):
        say(attempt='matching', result='model')
        _write(outdir, name, raw, 'model', dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, b in model.items() if b)))
        say(final='certified', route='matching_model', answer=True, sha256=h)
        return True
    say(attempt='matching', result=why if model is None else 'model fails a clause')
    import experiments.claude_ae5_new_routes_audit as AE5
    fam, holes = AE5.structure(cnf)
    if not fam or len(holes) < 2:
        say(attempt='structure', result='none')
        return False
    k = len(fam) // len(holes)
    if len(fam) > k * len(holes) and k >= 1:
        import experiments.claude_ad3_totalizer_tree as AD3
        import experiments.claude_ae7_totalizer_route as AE7
        import experiments.claude_af11_fast_tree as AF11
        trees = []
        for hh in holes:
            t = AF11.recover_tree(list(hh['lits']), [tuple(c) for c in hh['local']], k)
            if t is None or not AE7.balanced_ok(t[0]):
                trees = None
                break
            trees.append(t)
        say(attempt='totalizer', result='trees' if trees else 'none')
        if trees:
            root0, order0 = trees[0]
            loc0 = [list(c) for c in AE7.tree_order(root0, holes[0]['local'])]
            top0 = max([abs(l) for c in loc0 for l in c] + [abs(l) for l in order0])
            pf, _ = AD3.proof(order0, root0, k, top0)
            out = [dict(lits=order0, c=k, local=loc0, counter='tree', proof=pf)]
            for (root, order), hh in zip(trees[1:], holes[1:]):
                out.append(dict(lits=order, c=k, local=[list(c) for c in AE7.tree_order(root, hh['local'])], counter='tree', ref=0, signed=True))
            _write(outdir, name, raw, 'cert', dict(format='oracle-cert-4', cnf_sha256=h, kind='capacity_hall',
                                                   pigeons=[list(x) for x in fam], holes=out))
            say(final='certified', route='totalizer_tree', answer=False, sha256=h)
            return True
    if len(holes) <= 8:
        r = hall_artifact(cnf, raw, h, outdir, name, say)
        if r:
            return True
    return False


def hall_artifact(cnf, raw, h, outdir, name, say):
    """AE5.hall's certificate (built and v4-verified there), kept as the artifact: AE5.hall's own clean-up is suppressed."""
    import experiments.claude_ae5_new_routes_audit as AE5
    keep = {}
    orig_unlink = Path.unlink

    def no_unlink(self, *a, **kw):
        if self.name.startswith(name + '.'):
            keep[self.name] = True
            return None
        return orig_unlink(self, *a, **kw)
    Path.unlink = no_unlink
    try:
        r = AE5.hall(cnf, raw, outdir, name)
    finally:
        Path.unlink = orig_unlink
    say(attempt='hall', result=r['result'])
    if r['result'] == 'certified':
        say(final='certified', route='hall_capacity', answer=False, sha256=h)
        return True
    for q in Path(outdir).glob(f'{name}.*'):
        q.unlink()
    return False


def run(x253work, w6, work):
    import experiments.claude_ae6_v7k25a as AE6
    AE6.ARMS.clear()
    AE6.ARMS.update(ARMS)
    AE6.OUT = OUT
    AE6.summarize = summarize
    AE6.run(x253work, w6, work)


def summarize(load0=None):
    import os
    rows = [json.loads(l) for l in open(OUT / 'run.jsonl')]
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    pre = ('ordering_stream', 'drop_pred_selective', 'matching_model', 'totalizer_tree', 'hall_capacity')
    s = {}
    for st in ('x253', 'w6'):
        rs = [r for r in rows if r['set'] == st]
        s[st] = dict(n=len(rs), v7k25=sum(ok(r['v7k25']) for r in rs), v7k23=sum(ok(r['v7k23']) for r in rs),
                     gains=[(r['id'], r['v7k25']['route'], r['v7k25']['cpu']) for r in rs if ok(r['v7k25']) and not ok(r['v7k23'])],
                     losses=[(r['id'], r['v7k23']['route'], r['v7k23']['cpu'], r['v7k25']['result']) for r in rs if ok(r['v7k23']) and not ok(r['v7k25'])],
                     pre_route_hits={k: sum(1 for r in rs if r['v7k25'].get('route') == k) for k in pre},
                     pre_route_failed_replay=[(r['id'], r['v7k25']['route'], r['v7k25'].get('replay')) for r in rs
                                              if r['v7k25'].get('route') in pre and not ok(r['v7k25'])],
                     wrong=[(r['id'], a) for r in rs for a in ARMS if ok(r[a]) and r['truth'] is not None and r[a].get('answer') is not None and r[a]['answer'] != r['truth']])
    s['load'] = [load0, os.getloadavg()]
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    elif sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'summarize':
        summarize()
