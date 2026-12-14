"""X204: ordering-principle SAT near-misses (one predecessor clause dropped) beyond n = 30: CDCL vs a direct model.

X195: ordering_35_drop_pred (X75-transformed) is uncertified by v7k11taf and v7j; X189 / X196 certify W6's
drop_pred_30 / 40 with a CDCL-first slice. A drop_pred formula has a model by construction: the element whose
predecessor clause is missing may be minimal.
direct(cnf), blind (sign- and name-agnostic, as V95.detect):
  1 predecessor clauses: the longest clause length L >= 2 with >= L variable-disjoint clauses of length L
    (n = L + 1 elements, n - 1 of them with a predecessor clause; the missing one is element m)
  2 x(j, i) for i != m: a literal l of clause C_i is x(j, i) with j the clause holding l's antisymmetry partner l'
    (a binary clause (-l v -l'), in literal space, so signed renamings are covered); the partners of literals in no predecessor clause are x(m, i), i.e. x(i, m)'s
    partner is x(m, i): every literal of C_i whose partner lies in no predecessor clause is x(m, i), and that
    partner is x(i, m)
  3 the model: the total order m first, then the other elements in clause order; x(a, b) := a before b
  4 checked against every clause (a failure means the structure is not what was assumed: decline)
Inputs: V43 ordering n = 25, 30, 35, 40, 50, 60, 80 with one predecessor clause dropped (the last, as X185 / X195),
X75-transformed and V88-renamed (seeds 'x204:<n>:<form>'), plus X195's ordering_35_drop_pred (bytes from X195's work
directory) and W6's ordering_drop_pred sources.
Measured per source: direct construction CPU and result; raw V89 CDCL time to model (cap 60 s, own process);
X196's gate (sat_shape_v4) value; every model checked.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x204_drop_pred run W6DIR X195WORK WORK
  python3 -m experiments.claude_x204_drop_pred cdcl CNF   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X204.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path('experiments/results/x204-drop-pred')


def direct(cnf):
    by_len = defaultdict(list)
    for c in cnf:
        by_len[len(c)].append(c)
    bins = [c for c in cnf if len(c) == 2]
    for L in sorted(by_len, reverse=True):
        if L < 2:
            break
        seen, pred = set(), []
        for c in by_len[L]:
            vs = {abs(l) for l in c}
            if not vs & seen:
                pred.append(c)
                seen |= vs
        n = L + 1
        if len(pred) != n - 1:
            continue
        home = {l: i for i, c in enumerate(pred) for l in c}         # elements 0 .. n-2 have clauses; m = n - 1
        m = n - 1
        partner = defaultdict(set)
        for a, b in bins:                                  # antisymmetry (-x(i, j) v -x(j, i)) in literal space
            if -a in home:
                partner[-a].add(-b)
            if -b in home:
                partner[-b].add(-a)
        lit = {}
        ok = True
        for l, i in home.items():
            ps = [p for p in partner[l] if p in home]
            if len(ps) == 1:
                lit[(home[ps[0]], i)] = l
            else:
                outside = [p for p in partner[l] if p not in home and abs(p) not in seen]
                if len(outside) != 1:
                    ok = False
                    break
                lit[(m, i)] = l
                lit[(i, m)] = outside[0]
        if not ok or len(lit) != n * (n - 1):
            continue
        pos = {m: 0, **{i: i + 1 for i in range(n - 1)}}
        model = {}
        for (a, b), l in lit.items():
            model[abs(l)] = (pos[a] < pos[b]) == (l > 0)
        for v in {abs(l) for c in cnf for l in c}:
            model.setdefault(v, False)
        if all(any(model[abs(l)] == (l > 0) for l in c) for c in cnf):
            return model
        return None
    return None


def cdcl(path):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (90, 91))
    sys.path.insert(0, 'verifier')
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_v93_cdcl_slice as V93
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    try:
        r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), 60.0)
    except (V93.Slice, TimeoutError):
        r = None
    cpu = round(time.process_time() - t0, 2)
    if r and r[0] == 'SAT':
        ok = all(any(r[1].get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=cpu)))
    else:
        print(json.dumps(dict(result='timeout' if not r else r[0], cpu=cpu)))


def run(w6, x195work, work):
    import experiments.claude_v43_proof_zoo as V43
    import experiments.claude_v88_signed_dispatch as V88
    import experiments.claude_x172_transcript_kind as K
    import experiments.claude_x75_class_invariance as X75
    import experiments.claude_y2_policy_v7b as Y2
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for n in (25, 30, 35, 40, 50, 60, 80):
        raw = [tuple(c) for c in V43.ordering(n)]
        sat = raw[:-n] + raw[-n + 1:]
        for form, cnf in (('transformed', X75.transform(sat, f'x204:{n}:t')), ('renamed', V88.rename(sat, f'x204:{n}:r'))):
            p = d / f'drop_pred_{n}_{form}.cnf'
            p.write_bytes(K.dimacs([tuple(c) for c in cnf]))
            items.append(dict(id=p.stem, n=n, path=str(p)))
    x195 = {r['id']: r for r in map(json.loads, open('experiments/results/x195-heldout2/run.jsonl'))}
    p = Path(x195work) / 'src' / 'ordering__35_drop_pred.cnf'
    assert hashlib.sha256(p.read_bytes()).hexdigest() == x195['ordering__35_drop_pred']['sha256']
    items.append(dict(id='x195_ordering__35_drop_pred', n=35, path=str(p)))
    for s in json.loads((Path(w6) / 'sources.json').read_text()):
        nm = s['aliases'][0]['name']
        if nm.startswith('ordering_drop_pred'):
            items.append(dict(id=f'w6_{nm}', n=int(nm.rsplit('_', 1)[1]), path=str(Path(w6) / 'src' / f"{s['id']}.cnf")))
    for it in items:
        b = Path(it['path']).read_bytes()
        it['sha256'] = hashlib.sha256(b).hexdigest()
        cnf = [tuple(c) for c in VM.read_dimacs(b)]
        it['clauses'] = len(cnf)
        t0 = time.process_time()
        m = direct(cnf)
        it['direct'] = dict(result='model' if m else 'declined', cpu=round(time.process_time() - t0, 3))
        it['sat_shape'] = bool(Y2.sat_shape_v4(cnf))

    def go(it):
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x204_drop_pred', 'cdcl', it['path']], capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(it, cdcl=ev[-1] if ev else dict(result='error'))
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(go, items))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(n=len(rows), direct_models=sum(r['direct']['result'] == 'model' for r in rows), cdcl_models=sum(r['cdcl']['result'] == 'model' for r in rows),
             bad_models=sum(r['cdcl']['result'] == 'bad_model' for r in rows), sat_shape=sum(r['sat_shape'] for r in rows),
             rows={r['id']: dict(clauses=r['clauses'], direct=r['direct'], cdcl=r['cdcl'], sat_shape=r['sat_shape']) for r in rows})
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:5])
    else:
        cdcl(sys.argv[2])
