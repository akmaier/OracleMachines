"""J22-03: the historical panel union reconciled independently from the raw receipt rows (records only).
Rows: the four panel ledgers' panels.jsonl (X255 grid run 1, X255, X259, X260), 978 rows. Arms are read from each row
(J22-01's rule: the dict entries with a 'result'; the reference is v7k22g, the other arm the row's candidate). Digest and
label: I22-08's key -> sha256 map; label = the row's own 'truth' (SAT / UNSAT), checked equal across rows of one digest
and against I22-08's manifest truth where the manifest has one (x246's 90 grid keys have none there).
Per original digest, membership is recorded for every ledger x role (candidate / reference) x scope (first row only /
all rows incl. selective repeats) x rule:
  recorded   result == 'certified' (the harness's ok());
  strict     result == 'certified' and worker CPU <= 10.0 s.
The union (any arm of any included ledger reports success) is counted by label for every rule x scope, with all four
ledgers and with each ledger left out; candidate-only and reference-only membership are counted alongside. Inputs that
are in the union only through X260 rows are listed for every variant (expected none), as are inputs whose membership
changes between rules or scopes.
Checker readings: a receipt carries the harness's replay string ('cert:ok' / 'model:ok') and the worker's CPU only; no
checker CPU and no retained witness path. Every certified receipt is listed as an unavailable checker reading.
Output: experiments/results/j22-03-panel-union/union.json; compared with the noon review's audit.json (pooled first rows,
strict rule: 58/60 SAT, 122/210 UNSAT; reference 176 -> 177 with repeats; union 180 either way).
Run from the repository root: python3 -m experiments.claude_j22_03_panel_union
Written by Opus (Claude Opus 5.5) for todo.md task J22-03.
"""
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path

R = Path('experiments/results')
OUT = R / 'j22-03-panel-union'
LEDGERS = {'X255 grid': R / 'x255-canon-shape-first/grid-run1/panels.jsonl', 'X255': R / 'x255-canon-shape-first/panels.jsonl',
           'X259': R / 'x259-split-gated/panels.jsonl', 'X260': R / 'x260-lazy-split/panels.jsonl'}
REF = 'v7k22g'
RULES = ('recorded', 'strict')
SCOPES = ('first', 'all')


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def success(x, rule):
    return x['result'] == 'certified' and (rule == 'recorded' or x['cpu'] <= 10.0)


def main():
    keys = json.loads((R / 'i22-08-x260-panel-identity/identity.json').read_bytes())['keys']
    mem = defaultdict(lambda: defaultdict(set))      # digest -> (ledger, role, scope, rule) -> {candidate labels}
    label, key_of, unavailable, receipts = {}, {}, [], Counter()
    for led, p in LEDGERS.items():
        for r in jl(p):
            k = f"{r['set']}:{r['id']}"
            d = keys[k]['sha256']
            assert keys[k]['truth'] in (None, r['truth']) and label.setdefault(d, r['truth']) == r['truth']   # x246: no manifest truth
            key_of[d] = k
            arms = sorted(a for a, v in r.items() if isinstance(v, dict) and 'result' in v)
            assert len(arms) == 2 and REF in arms
            cand = arms[0] if arms[1] == REF else arms[1]
            for role, arm in (('candidate', cand), ('reference', REF)):
                x = r[arm]
                assert x['result'] in ('certified', 'timeout')
                receipts[(x['result'], x.get('replay'))] += 1
                if x['result'] == 'certified':
                    assert x.get('replay') == ('model:ok' if r['truth'] else 'cert:ok')
                    assert not any(f in x for f in ('check_cpu', 'checker_cpu', 'verify_cpu', 'witness', 'path'))
                    unavailable.append(dict(ledger=led, key=k, run=r['run'], arm=arm, role=role, replay=x['replay'], worker_cpu=x['cpu']))
                for scope, rule in product(SCOPES, RULES):
                    if (scope == 'all' or r['run'] == '') and success(x, rule):
                        mem[d][(led, role, scope, rule)].add(arm)
    assert len(label) == 270
    lab = lambda d: 'SAT' if label[d] else 'UNSAT'
    inputs = Counter(lab(d) for d in label)

    def members(rule, scope, ledgers, role=None):
        return {d for d in label if any(k[2] == scope and k[3] == rule and k[0] in ledgers and (role is None or k[1] == role) for k in mem[d])}

    def count(s):
        c = Counter(lab(d) for d in s)
        return dict(SAT=c['SAT'], UNSAT=c['UNSAT'], total=len(s))

    variants, x260_only = {}, {}
    for rule, scope in product(RULES, SCOPES):
        for left_out in (None, *LEDGERS):
            inc = [l for l in LEDGERS if l != left_out]
            name = f'{rule} rule, {scope} rows, ' + ('all ledgers' if left_out is None else f'without {left_out}')
            u, c, rf = members(rule, scope, inc), members(rule, scope, inc, 'candidate'), members(rule, scope, inc, 'reference')
            variants[name] = dict(union=count(u), candidate=count(c), reference=count(rf), candidate_not_reference=count(c - rf),
                                  reference_not_candidate=count(rf - c), outside=count(set(label) - u))
        full = members(rule, scope, list(LEDGERS))
        without = members(rule, scope, [l for l in LEDGERS if l != 'X260'])
        x260_only[f'{rule} rule, {scope} rows'] = sorted(key_of[d] for d in full - without)
    # per digest record
    per = {}
    for d in sorted(label, key=lambda d: key_of[d]):
        per[key_of[d]] = dict(sha256=d, label=lab(d), membership={f'{l} {ro} {s} {ru}': sorted(v) for (l, ro, s, ru), v in sorted(mem[d].items())},
                              union={f'{ru} {s}': d in members(ru, s, list(LEDGERS)) for ru, s in product(RULES, SCOPES)})
    changes = {k: v['union'] for k, v in per.items() if len(set(v['union'].values())) > 1}
    rule_only = {sc: {k: [f'{l} {ro}' for l in LEDGERS for ro in ('candidate', 'reference')
                          if f'{l} {ro} {sc} recorded' in v['membership'] and f'{l} {ro} {sc} strict' not in v['membership']]
                      for k, v in per.items()} for sc in SCOPES}
    rule_only = {sc: {k: v for k, v in d.items() if v} for sc, d in rule_only.items()}
    # inputs that leave the union, or the reference set, when one ledger is left out; candidate-only inputs
    lost = {}
    for rule, scope in product(RULES, SCOPES):
        full = members(rule, scope, list(LEDGERS))
        fref = members(rule, scope, list(LEDGERS), 'reference')
        for l in LEDGERS:
            inc = [x for x in LEDGERS if x != l]
            u, rf = full - members(rule, scope, inc), fref - members(rule, scope, inc, 'reference')
            if u or rf:
                lost[f'{rule} rule, {scope} rows, without {l}'] = dict(union=sorted(key_of[d] for d in u), reference=sorted(key_of[d] for d in rf))
    cand_only = {f'{ru} rule, {sc} rows': sorted(key_of[d] for d in members(ru, sc, list(LEDGERS), 'candidate') - members(ru, sc, list(LEDGERS), 'reference'))
                 for ru, sc in product(RULES, SCOPES)}
    base = variants['strict rule, first rows, all ledgers']
    rev = json.loads((R / 'cnf-opus-dec22-noon-review/audit.json').read_bytes())['panels']['pooled_worker_10s']
    review = dict(first_SAT=rev['first_SAT']['any'], first_UNSAT=rev['first_UNSAT']['any'], reference_first=rev['first_SAT']['reference'] + rev['first_UNSAT']['reference'],
                  reference_all=rev['all_SAT']['reference'] + rev['all_UNSAT']['reference'],
                  union_all=rev['all_SAT']['any'] + rev['all_UNSAT']['any'],
                  unique_to_X260_candidate=sum(rev[s]['unique_to_X260_candidate'] for s in ('first_SAT', 'first_UNSAT', 'all_SAT', 'all_UNSAT')))
    mine = dict(first_SAT=base['union']['SAT'], first_UNSAT=base['union']['UNSAT'], reference_first=base['reference']['total'],
                reference_all=variants['strict rule, all rows, all ledgers']['reference']['total'],
                union_all=variants['strict rule, all rows, all ledgers']['union']['total'],
                unique_to_X260_candidate=sum(len(v) for v in x260_only.values()))
    comparison = dict(noon_review=review, recount=mine, agree=review == mine)
    assert comparison['agree'], comparison
    summ = dict(rows=sum(len(jl(p)) for p in LEDGERS.values()), inputs=dict(inputs), receipts={f'{a} / {b}': n for (a, b), n in sorted(receipts.items(), key=str)},
                variants=variants, x260_only=x260_only, x260_only_total=sum(len(v) for v in x260_only.values()),
                inputs_whose_union_membership_changes_with_rule_or_scope=changes,
                ledger_memberships_lost_by_strict_rule=rule_only, lost_when_one_ledger_is_left_out=lost, candidate_not_reference=cand_only,
                checker_readings=dict(certified_receipts=len(unavailable), with_checker_cpu=0, with_retained_witness_path=0,
                                      replay_strings=dict(Counter(u['replay'] for u in unavailable)),
                                      by_ledger=dict(Counter(u['ledger'] for u in unavailable))),
                comparison=comparison)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'union.json').write_text(json.dumps(dict(summary=summ, inputs=per, unavailable_checker_readings=unavailable), indent=1) + '\n')
    print(json.dumps({k: v for k, v in summ.items() if k != 'variants'}, indent=1))
    for n, v in variants.items():
        print(n.ljust(48), v['union'], 'cand', v['candidate']['total'], 'ref', v['reference']['total'], 'c-r', v['candidate_not_reference']['total'], 'r-c', v['reference_not_candidate']['total'])


if __name__ == '__main__':
    main()
