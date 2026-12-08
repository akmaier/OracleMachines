"""V1: a separator refutation checker that rejects the December 8 forgery.

R1's replay_refutation (claude_r1_separator_clauses, left unchanged for
comparison) takes the cut from the FIRST row's boundary keys and counts
coverage by projecting each row onto those keys. A row may therefore carry
extra boundary variables: the review's five-clause SAT source
[[1], [2], [1, 3], [1, 4], [1, 2]] gets the rows {1: F} -> clause (1) and
{1: T, 2: F} -> clause (2); both clauses are falsified by their rows and the
projections cover {1}, so the old checker accepts a refutation of a
satisfiable source.

check() below accepts a certificate only if
  * DOMAIN: info['separator'] is a non-empty list of distinct ints, each a
    variable of the normalized source; it is the one declared domain S;
  * TYPES: every row is a dict with exactly the keys of its kind;
    boundary keys are canonical decimal strings (or ints), values real bools;
  * COVERAGE: every row's boundary keys are exactly S, and the rows'
    assignments are pairwise distinct and number exactly 2^|S|;
  * REASONS, per row:
      separator_clause -- the clause (distinct int literals) is a clause of
        the normalized source, lies on S and is falsified by the row;
      component -- the listed variables are distinct ints of the source,
        disjoint from S and non-empty; every source clause touching them
        lies inside them plus S; and those clauses plus the row's S-units
        are refuted by the oracle (z3);
  * the empty_clause certificate is exactly one row {'kind': 'empty_clause'}
    and the normalized source contains the empty clause.
Soundness: every total assignment agrees with exactly one row on S, and
that row names source clauses that this assignment falsifies.

Panels:
  * the forgery, canonically and under the signed shuffles 612383 and 1201
    (certificate renamed with the shuffle);
  * mutations of authentic proofs (R1 witnesses including the two-variable
    cut, and the first panel refutation): extra, missing, duplicate and
    reordered rows; an extra / missing boundary variable; empty clauses;
    ill-typed values; mismatched declared domain; bad component rows;
  * authentic replay: every R1 refutation on the R1 witnesses (with shuffles)
    and R1's 184-input panel, and on every F114 input whose decision came from
    R1 and is UNSAT -- the old and new checkers must both accept.

Run from the repository root: python3 -m experiments.claude_v1_separator_checker
Written by Opus (Claude Opus 5.5) for todo.md task V1.
"""
from collections import Counter
import copy
import json
from pathlib import Path
import time

import experiments.cnf_two_center_router as R
from experiments.claude_r1_separator_clauses import (SIGNED, panel_inputs, replay_refutation as old_check,
                                                     separator_route, witnesses)
from experiments.measure_cnf_one_bit_bounds import oracle, presentation

OUT = Path('experiments/results/claude-v1-separator-checker')
FORGERY = Path('experiments/results/cnf-opus-dec08-review/separator-counterexample.json')
ROW_KEYS = {'separator_clause': {'kind', 'boundary', 'clause'},
            'component': {'kind', 'boundary', 'component_variables'}}


def _var(k):
    """A boundary key: an int, or the canonical decimal string of a positive int."""
    if type(k) is int:
        v = k
    elif type(k) is str and k.isdigit() and str(int(k)) == k:
        v = int(k)
    else:
        return None
    return v if v > 0 else None


def check(raw, info):
    """(accepted, reason). Independent of the router; uses the original clauses only."""
    cnf = R.physical_normalize(raw, Counter())
    clauses = {frozenset(c) for c in cnf}
    names = {abs(l) for c in cnf for l in c}
    if type(info) is not dict or type(info.get('refutation')) is not list or not info['refutation']:
        return False, 'no refutation list'
    rows = info['refutation']
    if rows[0] == {'kind': 'empty_clause'}:
        if len(rows) != 1:
            return False, 'empty_clause certificate with extra rows'
        return (frozenset() in clauses), ('accepted' if frozenset() in clauses else 'no empty clause in source')
    sep = info.get('separator')
    if type(sep) is not list or not sep or any(type(v) is not int or v <= 0 for v in sep) or len(set(sep)) != len(sep):
        return False, 'declared separator is not a non-empty list of distinct variables'
    S = set(sep)
    if not S <= names:
        return False, 'separator variable not in source'
    if len(rows) != 2 ** len(S):
        return False, f'{len(rows)} rows for 2^{len(S)} assignments'
    seen = set()
    for row in rows:
        if type(row) is not dict or row.get('kind') not in ROW_KEYS or set(row) != ROW_KEYS[row['kind']]:
            return False, 'ill-typed row'
        b = row['boundary']
        if type(b) is not dict:
            return False, 'ill-typed boundary'
        value = {}
        for k, x in b.items():
            v = _var(k)
            if v is None or type(x) is not bool or v in value:
                return False, 'ill-typed boundary entry'
            value[v] = x
        if set(value) != S:
            return False, 'boundary domain differs from the declared separator'
        key = tuple(value[v] for v in sep)
        if key in seen:
            return False, 'duplicate boundary assignment'
        seen.add(key)
        if row['kind'] == 'separator_clause':
            c = row['clause']
            if type(c) is not list or any(type(l) is not int or l == 0 for l in c) or len(set(c)) != len(c):
                return False, 'ill-typed clause'
            if frozenset(c) not in clauses:
                return False, 'clause not in source'
            if any(abs(l) not in S for l in c):
                return False, 'clause leaves the separator'
            if any(value[abs(l)] == (l > 0) for l in c):
                return False, 'clause satisfied by its row'
        else:
            vs = row['component_variables']
            if type(vs) is not list or not vs or any(type(v) is not int for v in vs) or len(set(vs)) != len(vs):
                return False, 'ill-typed component'
            vs = set(vs)
            if vs & S or not vs <= names:
                return False, 'component overlaps the separator or names unknown variables'
            part = [c for c in cnf if {abs(l) for l in c} & vs]
            if any(not {abs(l) for l in c} <= vs | S for c in part):
                return False, 'component not closed'
            if oracle(part + [(v if value[v] else -v,) for v in sep]):
                return False, 'component satisfiable under its row'
    assert len(seen) == 2 ** len(S)
    return True, 'accepted'


def rename(info, mapping):
    """The certificate under a signed renaming mapping[v] = +-v'."""
    def lit(l):
        m = mapping[abs(l)]
        return m if l > 0 else -m
    out = copy.deepcopy(info)
    if 'separator' in out:
        out['separator'] = [abs(mapping[v]) for v in out['separator']]
    for row in out['refutation']:
        if 'boundary' in row:
            row['boundary'] = {str(abs(mapping[int(k)])): (x if mapping[int(k)] > 0 else not x)
                               for k, x in row['boundary'].items()}
        if 'clause' in row:
            row['clause'] = [lit(l) for l in row['clause']]
        if 'component_variables' in row:
            row['component_variables'] = [abs(mapping[v]) for v in row['component_variables']]
    return out


def both(raw, info):
    try:
        old = bool(old_check(raw, info))
    except Exception as e:
        old = f'exception: {type(e).__name__}'
    return old, check(raw, info)


def mutations(raw, info):
    """Named forgeries of an authentic separator refutation (all must be rejected)."""
    cnf = R.physical_normalize(raw, Counter())
    sep, rows = info['separator'], info['refutation']
    outside = next(v for v in sorted({abs(l) for c in cnf for l in c}) if v not in sep)
    m = {}

    def mut(name, f):
        x = copy.deepcopy(info)
        f(x)
        m[name] = x
    mut('extra_row', lambda x: x['refutation'].append(copy.deepcopy(x['refutation'][0])))
    mut('missing_row', lambda x: x['refutation'].pop())
    mut('duplicate_row', lambda x: x['refutation'].__setitem__(-1, copy.deepcopy(x['refutation'][0])))
    mut('extra_boundary_variable', lambda x: x['refutation'][0]['boundary'].__setitem__(str(outside), False))
    mut('extra_boundary_variable_last_row', lambda x: x['refutation'][-1]['boundary'].__setitem__(str(outside), False))
    mut('missing_boundary_variable', lambda x: x['refutation'][0]['boundary'].pop(str(sep[0])))
    mut('separator_field_shrunk', lambda x: x.__setitem__('separator', sep[:-1]) if len(sep) > 1
        else x.__setitem__('separator', [outside]))
    mut('separator_field_absent', lambda x: x.pop('separator'))
    mut('string_bool', lambda x: x['refutation'][0]['boundary'].__setitem__(str(sep[0]), 'false'))
    mut('int_bool', lambda x: x['refutation'][0]['boundary'].__setitem__(
        str(sep[0]), int(x['refutation'][0]['boundary'][str(sep[0])])))
    mut('unknown_kind', lambda x: x['refutation'][0].__setitem__('kind', 'trust_me'))
    mut('extra_row_key', lambda x: x['refutation'][0].__setitem__('note', 1))
    mut('empty_clause_row', lambda x: x['refutation'].__setitem__(0, dict(
        kind='separator_clause', boundary=x['refutation'][0]['boundary'], clause=[])))
    mut('empty_clause_certificate', lambda x: x.__setitem__('refutation', [dict(kind='empty_clause')]))
    mut('empty_component', lambda x: x['refutation'].__setitem__(0, dict(
        kind='component', boundary=x['refutation'][0]['boundary'], component_variables=[])))
    mut('component_includes_separator', lambda x: x['refutation'].__setitem__(0, dict(
        kind='component', boundary=x['refutation'][0]['boundary'], component_variables=[sep[0], outside])))
    mut('flipped_boundary', lambda x: x['refutation'][0]['boundary'].__setitem__(
        str(sep[0]), not x['refutation'][0]['boundary'][str(sep[0])]))
    return m


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.process_time()
    out = dict(forgery=[], mutations=[], authentic=Counter())
    # 1. The review's forgery and its signed shuffles.
    fx = json.loads(FORGERY.read_text())
    for shuffle in (None,) + SIGNED:
        raw, mp = presentation(fx['raw'], shuffle)
        cert = fx['certificate'] if shuffle is None else rename(fx['certificate'], mp)
        assert oracle(R.physical_normalize(raw, Counter())), 'forgery source must be SAT'
        old, new = both(raw, cert)
        out['forgery'].append(dict(shuffle=shuffle, old_accepts=old, new=new))
        assert new[0] is False
    # 2. Mutations of authentic proofs, including the real two-variable cut.
    bases = [(n, w) for n, w in witnesses().items() if n in ('binary_cut_unsat', 'two_k4_one_vertex_unsat',
                                                             'codex_unit_unsat')]
    first_panel = next(((f'panel:{cls}', s) for cls, s in panel_inputs()
                        if separator_route(s, Counter())[0] is False), None)
    bases += [first_panel] if first_panel else []
    for name, raw in bases:
        for shuffle in (None,) + SIGNED:
            src = raw if shuffle is None else presentation(raw, shuffle)[0]
            ans, reason, info = separator_route(src, Counter())
            assert ans is False and reason == 'separator_unsat', (name, reason)
            info = json.loads(json.dumps(info))
            assert check(src, info) == (True, 'accepted')
            rev = dict(info, refutation=info['refutation'][::-1])
            rec = dict(base=name, shuffle=shuffle, separator_size=len(info['separator']),
                       rows=len(info['refutation']), reordered=both(src, rev))
            assert rec['reordered'][1][0] is True
            rec['rejected'] = {}
            for mname, forged in mutations(src, info).items():
                old, new = both(src, forged)
                assert new[0] is False, (name, mname)
                rec['rejected'][mname] = dict(old_accepts=old, reason=new[1])
            out['mutations'].append(rec)
            print(json.dumps(dict(base=name, shuffle=shuffle, sep=len(info['separator']),
                                  old_accepts=[k for k, v in rec['rejected'].items() if v['old_accepts'] is True])),
                  flush=True)
    # A genuine empty-clause certificate.
    ans, _, info = separator_route([(1, 2), ()], Counter())
    out['empty_clause_authentic'] = both([(1, 2), ()], info)
    assert out['empty_clause_authentic'][1][0] is True
    # 3. Authentic replay.
    srcs = [(f'witness:{n}', w if s is None else presentation(w, s)[0])
            for n, w in witnesses().items() for s in (None,) + SIGNED]
    srcs += [(f'r1_panel:{cls}', s) for cls, s in panel_inputs()]
    import experiments.claude_f114_union as F114
    f114 = {(r['panel'], r['name']) for line in (F114.OUT / 'run.jsonl').read_text().splitlines()
            if line.startswith('{"panel"') for r in [json.loads(line)]
            if r['new_step'] == 'r1_separator' and r['truth'] is False and r['new']}
    srcs += [(f'f114:{x["panel"]}', x['raw']) for x in F114.inputs() if (x['panel'], x['name']) in f114]
    a = out['authentic']
    for cls, src in srcs:
        ans, reason, info = separator_route(src, Counter())
        if ans is not False:
            continue
        info = json.loads(json.dumps(info))
        old, new = both(src, info)
        group = cls.split(':')[0]
        a[f'{group}|refutations'] += 1
        a[f'{group}|old_accepts'] += old is True
        a[f'{group}|new_accepts'] += new[0] is True
        a[f'{group}|kind:{info["refutation"][0]["kind"]}'] += 1
        if new[0] is not True:
            print(json.dumps(dict(authentic_rejected=cls, reason=new[1])), flush=True)
    out['f114_r1_unsat_inputs'] = len(f114)
    out['cpu_seconds'] = round(time.process_time() - t0, 1)
    out['authentic'] = dict(sorted(a.items()))
    (OUT / 'run.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(dict(forgery=out['forgery'], authentic=out['authentic'],
                          empty_clause_authentic=out['empty_clause_authentic'],
                          f114_r1_unsat_inputs=len(f114), cpu_seconds=out['cpu_seconds']), indent=1, default=str))


if __name__ == '__main__':
    main()
