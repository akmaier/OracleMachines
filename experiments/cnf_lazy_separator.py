"""Delay exact blocking-clause construction without changing mixed decisions.

Full-scope blocking clauses from multiple tables are the complement of their
live-row intersection. Count that union and explicit-clause overlaps without
enumerating dead tuples. Keep the original virtual conversion debit, so choices,
limits and certificates can be compared exactly; this is not reclaimed budget.
"""
from collections import Counter
from experiments import cnf_mixed_separator as prior

FORMAT=prior.FORMAT
STATE_LIMIT=prior.STATE_LIMIT
BAG_LIMIT=prior.BAG_LIMIT
WORK_LIMIT=prior.WORK_LIMIT
PAIR_LIMIT=prior.PAIR_LIMIT
MESSAGE_LIMIT=prior.MESSAGE_LIMIT
ORDER_LIMIT=prior.ORDER_LIMIT
CONVERSION_LIMIT=prior.CONVERSION_LIMIT
check=prior.check


def summary(i,pivot,buckets,children,separators,messages,counts,conversion_limit=None):
    """Summarize canonical internal clauses and checked, unique Boolean table rows."""
    charge=0
    for child in children[i]:
        m=messages[child];counts['lazy_conversion_admissions']+=1
        if m['kind']=='table' and m['data'] and len(m['data']) != 1 << len(separators[child]):
            size=1 << len(separators[child]);charge+=size+(size-len(m['data']))*(1+len(separators[child]))
    if conversion_limit is not None and charge>conversion_limit:return None,charge
    explicit=set(buckets[i]);counts['lazy_explicit_literal_charge']+=sum(map(len,buckets[i]));groups={}
    for child in children[i]:
        m=messages[child];scope=separators[child]
        if m['kind']=='clause':
            explicit.update(map(tuple,m['data']));counts['lazy_explicit_literal_charge']+=sum(map(len,m['data']))
        elif not m['data']:
            explicit.add(());counts['lazy_constant_folds']+=1
        elif len(m['data'])==1 << len(scope):counts['lazy_constant_folds']+=1
        else:
            key=tuple(sorted(scope));positions=[scope.index(v) for v in key]
            counts['lazy_scope_position_charge']+=len(scope)**2
            rows={tuple(row[j] for j in positions) for row in m['data']}
            counts['lazy_live_cells']+=len(m['data'])*len(scope)
            if key in groups:
                left,right=groups[key],rows
                if len(left)>len(right):left,right=right,left
                counts['lazy_intersection_lookups']+=len(left)
                groups[key]={row for row in left if row in right}
            else:groups[key]=rows
    positive=negative=positive_tails=negative_tails=neutral_units=input_units=0
    for scope,live in groups.items():
        width=len(scope);dead=(1 << width)-len(live);input_units+=dead*(1+width)
        if pivot in scope:
            j=scope.index(pivot);live_true=sum(row[j] for row in live)
            counts['lazy_polarity_row_visits']+=len(live)
            p=(1 << (width-1))-(len(live)-live_true);n=(1 << (width-1))-live_true
            positive+=p;negative+=n;positive_tails+=p*(width-1);negative_tails+=n*(width-1)
        else:neutral_units+=dead*(1+width)
    for c in sorted(explicit):
        counts['lazy_explicit_overlap_literal_charge']+=len(c)
        scope=tuple(sorted(abs(v) for v in c));live=groups.get(scope)
        if live is not None:
            false_values={abs(v):v<0 for v in c};counts['lazy_explicit_overlap_lookups']+=1
            if tuple(false_values[v] for v in scope) not in live:
                counts['lazy_duplicate_explicit_clauses']+=1;continue
        input_units+=1+len(c)
        if pivot in c:positive+=1;positive_tails+=len(c)-1
        elif -pivot in c:negative+=1;negative_tails+=len(c)-1
        else:neutral_units+=1+len(c)
    pairs=positive*negative
    output=neutral_units+pairs+negative*positive_tails+positive*negative_tails
    return (pairs,output,input_units+output),charge


def choose(stats,states,spent,limits):
    clause_ok=stats is not None and stats[0]<=limits['pair_limit'] and spent['work']+stats[2]<=limits['work_limit'] and spent['storage']+stats[1]<=limits['message_limit']
    table_ok=states<=limits['bag_limit'] and spent['states']+states<=limits['state_limit']
    if clause_ok and (not table_ok or stats[2]<states):return 'clause'
    if table_ok:return 'table'
    return None


def discover(source,counts=None,*,state_limit=STATE_LIMIT,bag_limit=BAG_LIMIT,work_limit=WORK_LIMIT,
             pair_limit=PAIR_LIMIT,message_limit=MESSAGE_LIMIT,order_limit=ORDER_LIMIT,conversion_limit=CONVERSION_LIMIT):
    counts=Counter() if counts is None else counts
    limits=dict(state_limit=state_limit,bag_limit=bag_limit,work_limit=work_limit,pair_limit=pair_limit,message_limit=message_limit)
    for value in (*limits.values(),order_limit,conversion_limit):
        if type(value) is not int or value<0:raise ValueError('Invalid limit')
    clauses,graph=prior.prior.prior.layout(source,counts)
    diag=dict(syntax_covered=True,normalized_clauses=len(clauses),active_variables=len(graph),edges=sum(map(len,graph.values()))//2)
    if () in clauses:
        diag['reason']='empty-clause';return dict(format=FORMAT,empty=True,order=[],messages=[]),diag
    order=prior.prior.prior.prior.min_fill(graph,counts,order_limit)
    if order is None:diag.update(reason='order-limit',answer=None);return None,diag
    separators,children,buckets=prior.prior.prior.prepare(clauses,graph,order,counts)
    proof=dict(format=FORMAT,empty=False,order=order,messages=[]);messages=proof['messages'];relations=[]
    spent=dict(work=0,storage=0,states=0);conversion_spent=materialized=0;reason='complete';blocked=None
    for i,v in enumerate(order):
        stats,conversion=summary(i,v,buckets,children,separators,messages,counts,conversion_limit-conversion_spent)
        if stats is not None:conversion_spent+=conversion;counts['lazy_virtual_conversion_units']+=conversion
        states=1 << (1+len(separators[i]));kind=choose(stats,states,spent,limits)
        if kind is None:
            reason='representation-limit';blocked=dict(index=i,table_states=states,conversion_blocked=stats is None,conversion_required=conversion);break
        if kind=='clause':
            active,actual_conversion=prior.cnf_inputs(i,buckets,children,separators,messages,counts)
            parts,pairs,output,charge=prior.estimates(active,v,counts)
            if (pairs,output,charge)!=stats or actual_conversion!=conversion:raise AssertionError('Summary disagrees with explicit proposal')
            materialized+=conversion;spent['work']+=charge;counts['mixed_reserved_clause_work']+=charge
            rows=[list(c) for c in prior.prior.project(parts,counts)];spent['storage']+=sum(1+len(c) for c in rows)
            relation=None;is_empty=[] in rows
        else:
            spent['states']+=states;counts['mixed_reserved_table_states']+=states
            rows=prior.make_table(i,order,separators,buckets,children,messages,relations,counts)
            relation={tuple(row) for row in rows};is_empty=not rows
        messages.append(dict(kind=kind,data=rows));relations.append(relation)
        if is_empty:reason='empty-message';break
    result=check(source,proof,counts)
    diag.update(reason=reason,answer=result['answer'],maximum_separator_size=max(map(len,separators),default=0),
        completed_messages=len(messages),clause_messages=sum(m['kind']=='clause' for m in messages),table_messages=sum(m['kind']=='table' for m in messages),
        retained_clause_units=spent['storage'],reserved_clause_work=spent['work'],reserved_table_states=spent['states'],
        retained_table_rows=sum(len(m['data']) for m in messages if m['kind']=='table'),conversion_units=conversion_spent,blocked=blocked,
        completed_owned_clauses=sum(map(len,buckets[:len(messages)])),materialized_conversion_units=materialized,
        avoided_conversion_units=conversion_spent-materialized)
    return proof,diag
