"""J22-01: a separate recount of I22-09's repeat flag, with every arm name derived from the receipt itself (records only).
I22-09 wrote candidate_arms_never_repeat_across_ledgers=True as a literal; it is false (noon review: both X255 logs ran
v7k22c on the same 90 grid inputs). I22-09's code and output stay untouched; this module recounts from the receipts.
Arm names: each receipt row's arm keys are the entries whose value is a dict with a 'result' field; every row must have
exactly two, one of them the reference. The reference is the one arm name common to every row of every panel ledger
(derived, then checked to be v7k22g); the other is the row's candidate. A receipt label is only an alias: the module
that ran it is read from the ledger's harness text (panels: the label rewrite in pair(); W6: the W.ARMS.update binding).
Repeat kinds, per original digest (I22-08's key -> digest map for panels, bytes_sha256 for W6):
  repeated input                  the digest has a first row ('' run / run.jsonl) in two or more ledgers;
  repeated candidate and input    the same (candidate, digest) has first rows in two or more ledgers -- counted both by
                                  receipt label and by resolved module;
  repeated reference and input    likewise for the reference arm;
  repeated trial within a ledger  further rows of the same key in one ledger: the selective '_r0'/'_r1' rows (W6:
                                  replay.jsonl), and any duplicate first row (expected none).
First rows and selective rows are counted separately. Fixtures (temporary copies only): the two X255 logs as stored; an
inert copy of the X255 grid log with its candidate renamed to a disjoint name; a copy with one duplicated first row; and
W6's shared aliases, which match by label but not by module.
Output: experiments/results/j22-01-repeat-recount/recount.json (with a machine-checkable comparison against I22-09's
repeats.json and the noon review's audit.json).
Run from the repository root: python3 -m experiments.claude_j22_01_repeat_recount
Written by Opus (Claude Opus 5.5) for todo.md task J22-01.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import shutil
import tempfile

R = Path('experiments/results')
OUT = R / 'j22-01-repeat-recount'
PANELS = {'X255 grid': (R / 'x255-canon-shape-first/grid-run1/panels.jsonl', 'experiments/claude_x255_canon_shape_first.py'),
          'X255': (R / 'x255-canon-shape-first/panels.jsonl', 'experiments/claude_x255_canon_shape_first.py'),
          'X259': (R / 'x259-split-gated/panels.jsonl', 'experiments/claude_x259_split_gated.py'),
          'X260': (R / 'x260-lazy-split/panels.jsonl', 'experiments/claude_x260_lazy_split.py')}
W6 = {'X255': (R / 'x255-canon-shape-first/w6', 'experiments/claude_x255_canon_shape_first.py'),
      'X260': (R / 'x260-lazy-split/w6', 'experiments/claude_x260_lazy_split.py')}
I22_09 = R / 'i22-09-repeat-audit/repeats.json'
REVIEW = R / 'cnf-opus-dec22-noon-review/audit.json'


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def arms(row):
    return sorted(k for k, v in row.items() if isinstance(v, dict) and 'result' in v)


def ok(x):
    return x['result'] == 'certified'


def panel_binding(module):
    """pair() of X255 / X259 / X260 rewrites X249's labels: candidate 'v7k22s' -> own label, bound to the own module;
    X249's reference 'v7k22g' (experiments.claude_x248_gate_slice) is left as is."""
    t = Path(module).read_text()
    lab = re.search(r"\(\"'v7k22s'\", \"'(v7k22\w)'\"\)", t).group(1)
    mod = re.search(r"\(\"'experiments\.claude_x249_shape_first'\", \"'(experiments\.\w+)'\"\)", t).group(1)
    x249 = Path('experiments/claude_x249_shape_first.py').read_text()
    assert "'v7k22g'" in x249 and "'experiments.claude_x248_gate_slice'" in x249
    return {lab: mod, 'v7k22g': 'experiments.claude_x248_gate_slice'}


def w6_binding(module):
    m = re.search(r"W\.ARMS\.update\((\{[^}]*\})\)", Path(module).read_text())
    return eval(m.group(1), {})


def recount(ledgers, digest, ref=None):
    """ledgers: {name: (rows, {label: module})}. Returns the repeat accounting."""
    if ref is None:
        common = set.intersection(*(set(arms(r)) for rows, _ in ledgers.values() for r in rows))
        assert len(common) == 1, common
        ref = common.pop()
    first, sel, dup_first = defaultdict(dict), Counter(), Counter()
    cand_labels = defaultdict(set)
    rows_n = Counter()
    for name, (rows, bind) in ledgers.items():
        for r in rows:
            a = arms(r)
            assert len(a) == 2 and ref in a, (name, a)
            cand = a[0] if a[1] == ref else a[1]
            cand_labels[name].add(cand)
            k = digest(r)
            rows_n[name] += 1
            rec = dict(candidate=cand, candidate_module=bind[cand], reference=ref, reference_module=bind[ref],
                       cand_ok=ok(r[cand]), ref_ok=ok(r[ref]))
            if r.get('run', '') == '' and 'rep' not in r:
                if k in first[name]:
                    dup_first[name] += 1
                else:
                    first[name][k] = rec
            else:
                sel[(name, k)] += 1
    inputs = Counter(k for f in first.values() for k in f)
    by = lambda field: Counter((f[k][field], k) for f in first.values() for k in f)
    cl, cm, rl, rm = by('candidate'), by('candidate_module'), by('reference'), by('reference_module')
    disc = {(n, k) for n, f in first.items() for k, v in f.items() if v['cand_ok'] != v['ref_ok']}
    return dict(reference=ref, candidates_by_ledger={n: sorted(v) for n, v in cand_labels.items()},
                rows=dict(rows_n), first_rows=sum(len(f) for f in first.values()),
                first_rows_by_ledger={n: len(f) for n, f in first.items()},
                selective_rows=sum(sel.values()), selective_rows_by_ledger=dict(Counter(n for (n, _), c in sel.items() for _ in range(c))),
                duplicate_first_rows=dict(dup_first),
                distinct_inputs=len(inputs), repeated_inputs=sum(c > 1 for c in inputs.values()),
                inputs_by_ledger_count=dict(sorted(Counter(inputs.values()).items())),
                distinct_candidate_input_pairs_by_label=len(cl), repeated_candidate_input_by_label=sum(c > 1 for c in cl.values()),
                distinct_candidate_input_pairs_by_module=len(cm), repeated_candidate_input_by_module=sum(c > 1 for c in cm.values()),
                repeated_reference_input_by_label=sum(c > 1 for c in rl.values()),
                repeated_reference_input_by_module=sum(c > 1 for c in rm.values()),
                repeated_candidate_input_ledgers=dict(Counter(' + '.join(sorted(n for n, f in first.items() if k in f and f[k]['candidate_module'] == m))
                                                              for (m, k), c in cm.items() if c > 1)),
                discordant_first_rows=len(disc), discordant_inputs=len({k for _, k in disc}),
                selective_only_after_discordant=all(key in disc for key in sel) and all(sel[key] == 2 for key in disc),
                within_ledger_repeated_keys=len(sel)), first


def panel_ledgers(paths=None):
    out = {}
    for name, (p, mod) in PANELS.items():
        out[name] = (jl((paths or {}).get(name, p)), panel_binding(mod))
    return out


def main():
    keys = json.loads((R / 'i22-08-x260-panel-identity/identity.json').read_bytes())['keys']
    pdig = lambda r: keys[f"{r['set']}:{r['id']}"]['sha256']
    P = panel_ledgers()
    panels, first = recount(P, pdig)
    ref = panels['reference']                                   # derived from all four panel ledgers
    assert ref == 'v7k22g'
    # X255 grid vs X255 full: per first row, outcome agreement of the repeated candidate and reference
    g, f = first['X255 grid'], first['X255']
    x255 = dict(shared_inputs=len(set(g) & set(f)), grid_inputs=len(g),
                same_candidate_label=sum(g[k]['candidate'] == f[k]['candidate'] for k in g),
                same_candidate_module=sum(g[k]['candidate_module'] == f[k]['candidate_module'] for k in g),
                candidate_first_status_same=sum(g[k]['cand_ok'] == f[k]['cand_ok'] for k in g),
                reference_first_status_same=sum(g[k]['ref_ok'] == f[k]['ref_ok'] for k in g))
    # W6: shared aliases across ledgers
    W = {}
    for n, (d, m) in W6.items():
        run = jl(d / 'run.jsonl')
        sha = {r['id']: r['bytes_sha256'] for r in run}
        rep = [dict(r, bytes_sha256=sha[r['id']]) for r in jl(d / 'replay.jsonl')]   # replay rows carry the id only
        W[n] = (run + rep, w6_binding(m))
    w6, _ = recount(W, lambda r: r['bytes_sha256'], ref='v7k17')
    w6['bindings'] = {n: b for n, (_, b) in W.items()}
    # fixtures on temporary copies
    fx = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        both = {n: P[n] for n in ('X255 grid', 'X255')}
        fx['two X255 logs as stored'] = recount(both, pdig, ref)[0]
        src = PANELS['X255 grid'][0]
        ren = tmp / 'grid_renamed.jsonl'
        ren.write_text(src.read_text().replace('"v7k22c"', '"zz_disjoint"'))
        rows = jl(ren)
        assert all('zz_disjoint' in r and 'v7k22c' not in r for r in rows)
        bind = dict(P['X255 grid'][1], zz_disjoint='inert.disjoint_module')
        fx['X255 grid copy with a disjoint candidate name'] = recount({'X255 grid copy': (rows, bind), 'X255': P['X255']}, pdig, ref)[0]
        dup = tmp / 'grid_dup.jsonl'
        lines = src.read_text().splitlines()
        dup.write_text('\n'.join(lines + [lines[0]]) + '\n')
        fx['X255 grid copy with one duplicated first row'] = recount({'X255 grid copy': (jl(dup), P['X255 grid'][1]), 'X255': P['X255']}, pdig, ref)[0]
        shutil.copy(src, tmp / 'unchanged.jsonl')
        assert (tmp / 'unchanged.jsonl').read_bytes() == src.read_bytes()
    a, b, c = (fx[k] for k in fx)
    checks = dict(
        stored_logs_repeat_90=a['repeated_candidate_input_by_label'] == 90 == a['repeated_candidate_input_by_module'] == a['repeated_inputs'],
        disjoint_name_removes_candidate_repeat=b['repeated_candidate_input_by_label'] == 0 and b['repeated_inputs'] == 90
        and b['repeated_reference_input_by_label'] == 90,
        duplicate_first_row_detected=c['duplicate_first_rows'] == {'X255 grid copy': 1} and c['first_rows'] == a['first_rows'],
        w6_alias_repeats_by_label_not_by_module=w6['repeated_candidate_input_by_label'] == 3500 and w6['repeated_candidate_input_by_module'] == 0
        and w6['repeated_reference_input_by_module'] == 3500)
    assert all(checks.values()), checks
    # comparison with I22-09 and the noon review
    old = json.loads(I22_09.read_bytes())['summary']
    rev = json.loads(REVIEW.read_bytes())
    revp = rev['panels']
    comparison = dict(
        i22_09=dict(path=str(I22_09), flag=old['candidate_arms_never_repeat_across_ledgers'], first_trials=old['first_trials'],
                    selective_rows=old['selective_repetitions']['rows'], same_trial_comparisons=old['same_trial_comparisons']),
        noon_review=dict(path=str(REVIEW), first_rows=revp['first_rows'], distinct_candidate_input_pairs=revp['distinct_candidate_input_pairs'],
                         selective_rows=revp['selective_rows'], selectively_repeated_inputs=revp['selectively_repeated_inputs']),
        recount=dict(flag=panels['repeated_candidate_input_by_module'] == 0, first_rows=panels['first_rows'],
                     distinct_candidate_input_pairs=panels['distinct_candidate_input_pairs_by_module'], selective_rows=panels['selective_rows'],
                     selectively_repeated_inputs=panels['discordant_inputs']))
    comparison['agree'] = dict(
        flag_corrected=comparison['i22_09']['flag'] is True and comparison['recount']['flag'] is False,
        first_rows=comparison['i22_09']['first_trials'] == comparison['noon_review']['first_rows'] == panels['first_rows'],
        selective_rows=comparison['i22_09']['selective_rows'] == comparison['noon_review']['selective_rows'] == panels['selective_rows'],
        pairs=comparison['noon_review']['distinct_candidate_input_pairs'] == panels['distinct_candidate_input_pairs_by_module'],
        repeated_inputs=comparison['noon_review']['selectively_repeated_inputs'] == panels['discordant_inputs'])
    assert all(comparison['agree'].values()), comparison
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(panels=panels, x255_grid_vs_full=x255, w6=w6, fixtures=fx, fixture_checks=checks, comparison=comparison)
    (OUT / 'recount.json').write_text(json.dumps(res, indent=1, default=list) + '\n')
    print(json.dumps(dict(panels=panels, x255_grid_vs_full=x255, fixture_checks=checks, comparison=comparison), indent=1, default=list))


if __name__ == '__main__':
    main()
