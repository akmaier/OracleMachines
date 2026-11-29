"""Exact Boolean separator messages with local clause/table representation.

One source-bound elimination plan composes both message types. Table-to-clause
conversion enumerates forbidden tuples under a separate charged cap. Selection
is a bounded heuristic, not a tractability claim.
"""
from collections import Counter
from itertools import product
from experiments import cnf_clause_separator as prior

FORMAT = 'cnf-mixed-separator-v1'
STATE_LIMIT = prior.prior.STATE_LIMIT
BAG_LIMIT = prior.prior.BAG_LIMIT
WORK_LIMIT = prior.WORK_LIMIT
PAIR_LIMIT = prior.PAIR_LIMIT
MESSAGE_LIMIT = prior.MESSAGE_LIMIT
ORDER_LIMIT = prior.ORDER_LIMIT
CONVERSION_LIMIT = 200000


def cnf_inputs(i,buckets,children,separators,messages,counts,conversion_limit=None):
    active=set(buckets[i]);counts['mixed_input_literal_charge']+=sum(map(len,buckets[i]))
    charge=0
    for child in children[i]:
        m=messages[child];counts['mixed_conversion_admissions']+=1
        if m['kind']=='table' and m['data'] and len(m['data'])!=1 << len(separators[child]):
            size=1 << len(separators[child]);charge+=size+(size-len(m['data']))*(1+len(separators[child]))
    if conversion_limit is not None and charge>conversion_limit:return None,charge
    for child in children[i]:
        m=messages[child]
        if m['kind']=='clause':
            active.update(map(tuple,m['data']));counts['mixed_input_literal_charge']+=sum(map(len,m['data']))
        elif not m['data']:
            active.add(());counts['mixed_constant_table_folds']+=1
        elif len(m['data'])==1 << len(separators[child]):
            counts['mixed_constant_table_folds']+=1
        else:
            relation={tuple(row) for row in m['data']};scope=separators[child]
            counts['mixed_conversion_input_cells']+=len(m['data'])*len(scope)
            for values in product((False,True),repeat=len(scope)):
                counts['mixed_conversion_tuple_tests']+=1
                if values not in relation:
                    clause=tuple(sorted(-v if value else v for v,value in zip(scope,values)))
                    active.add(clause);counts['mixed_conversion_output_literals']+=len(clause)
    counts['mixed_conversion_reserved_units']+=charge
    return sorted(active),charge

def holds(i,value,assignment,order,buckets,children,separators,messages,relations,counts):
    assignment[order[i]]=value;counts['mixed_candidate_assignments']+=1
    for c in buckets[i]:
        counts['mixed_source_clause_checks']+=1;counts['mixed_literal_charge']+=len(c)
        if not any(assignment[abs(v)]==(v>0) for v in c):return False
    for child in children[i]:
        m=messages[child]
        if m['kind']=='table':
            counts['mixed_table_lookups']+=1;counts['mixed_lookup_scope_charge']+=len(separators[child])
            if tuple(assignment[v] for v in separators[child]) not in relations[child]:return False
        else:
            for c in m['data']:
                counts['mixed_clause_child_checks']+=1;counts['mixed_literal_charge']+=len(c)
                if not any(assignment[abs(v)]==(v>0) for v in c):return False
    return True


def make_table(i,order,separators,buckets,children,messages,relations,counts):
    rows=[]
    for values in product((False,True),repeat=len(separators[i])):
        assignment=dict(zip(separators[i],values))
        if any(holds(i,v,assignment,order,buckets,children,separators,messages,relations,counts) for v in (False,True)):
            rows.append(list(values))
    return rows


def estimates(active,pivot,counts):
    parts=prior.partition(active,pivot,counts);positive,negative,neutral=parts
    pairs=len(positive)*len(negative)
    output=sum(1+len(c) for c in neutral)+pairs+len(negative)*sum(map(len,positive))+len(positive)*sum(map(len,negative))
    return parts,pairs,output,sum(1+len(c) for c in active)+output


def choose(active,pivot,states,spent,limits,counts):
    proposal=None
    if active is not None:
        parts,pairs,output,charge=estimates(active,pivot,counts)
        if pairs<=limits['pair_limit'] and spent['work']+charge<=limits['work_limit'] and spent['storage']+output<=limits['message_limit']:
            proposal=(parts,charge)
    table_ok=states<=limits['bag_limit'] and spent['states']+states<=limits['state_limit']
    # Compare fixed, cheap proposal bounds, not labels or outcomes. These units
    # are heuristic scores; actual clause scans and verification are measured.
    if proposal is not None and (not table_ok or proposal[1]<states):return 'clause',proposal
    if table_ok:return 'table',None
    return None,None


def check(source,proof,counts=None):
    counts=Counter() if counts is None else counts
    clauses,graph=prior.prior.layout(source,counts)
    if type(proof) is not dict or set(proof)!={'format','empty','order','messages'} or proof['format']!=FORMAT or type(proof['empty']) is not bool:
        raise ValueError('Invalid mixed separator certificate')
    if proof['empty']:
        if () not in clauses or proof['order']!=[] or proof['messages']!=[]:raise ValueError('Missing source empty clause')
        return dict(answer=False,model=None)
    order=proof['order'];separators,children,buckets=prior.prior.prepare(clauses,graph,order,counts)
    supplied=proof['messages']
    if type(supplied) is not list or len(supplied)>len(order):raise ValueError('Invalid mixed message prefix')
    messages=[];relations=[];empty=False
    for i,m in enumerate(supplied):
        if type(m) is not dict or set(m)!={'kind','data'} or m['kind'] not in ('clause','table') or type(m['data']) is not list:
            raise ValueError('Invalid message schema')
        rows=m['data']
        if m['kind']=='table':
            if any(type(row) is not list or any(type(v) is not bool for v in row) for row in rows):raise ValueError('Invalid table row syntax')
            relation={tuple(row) for row in rows};expected=[]
            for values in product((False,True),repeat=len(separators[i])):
                assignment=dict(zip(separators[i],values))
                feasible=any(holds(i,v,assignment,order,buckets,children,separators,messages,relations,counts) for v in (False,True))
                if feasible!=(values in relation):raise ValueError('Inexact mixed table relation')
                if feasible:expected.append(list(values))
            if rows!=expected:raise ValueError('Noncanonical mixed table rows')
            empty |= not rows
        else:
            if any(type(c) is not list or any(type(v) is not int or not v for v in c) for c in rows):raise ValueError('Invalid clause row syntax')
            if any(abs(v) not in separators[i] for c in rows for v in c):raise ValueError('Foreign separator variable')
            active,_=cnf_inputs(i,buckets,children,separators,messages,counts)
            v=order[i];expected={c for c in active if v not in c and -v not in c}
            for a in active:
                counts['mixed_check_left_literal_charge']+=len(a)
                if v not in a:continue
                for b in active:
                    counts['mixed_check_right_literal_charge']+=len(b)
                    if -v not in b:continue
                    counts['mixed_checked_pairs']+=1
                    c=(set(a)-{v}) | (set(b)-{-v})
                    if not any(-l in c for l in c):expected.add(tuple(sorted(c)))
            expected=[()] if () in expected else sorted(expected)
            if rows!=[list(c) for c in expected]:raise ValueError('Inexact mixed clause relation')
            relation=None;empty |= () in expected
        messages.append(m);relations.append(relation)
    if empty:return dict(answer=False,model=None)
    if len(messages)!=len(order):return dict(answer=None,model=None)
    selected={}
    for i in reversed(range(len(order))):
        for value in (False,True):
            if holds(i,value,selected,order,buckets,children,separators,messages,relations,counts):break
        else:raise ValueError('Nonextendible mixed separator assignment')
    names=sorted({abs(v) for c in source for v in c})
    model=dict(format=prior.prior.witness.FORMAT,names=names,values=[selected.get(v,False) for v in names])
    return prior.prior.witness.check(source,model,counts)


def discover(source,counts=None,*,state_limit=STATE_LIMIT,bag_limit=BAG_LIMIT,work_limit=WORK_LIMIT,
             pair_limit=PAIR_LIMIT,message_limit=MESSAGE_LIMIT,order_limit=ORDER_LIMIT,conversion_limit=CONVERSION_LIMIT):
    counts=Counter() if counts is None else counts
    limits=dict(state_limit=state_limit,bag_limit=bag_limit,work_limit=work_limit,pair_limit=pair_limit,message_limit=message_limit)
    for value in (*limits.values(),order_limit,conversion_limit):
        if type(value) is not int or value<0:raise ValueError('Invalid limit')
    clauses,graph=prior.prior.layout(source,counts)
    diag=dict(syntax_covered=True,normalized_clauses=len(clauses),active_variables=len(graph),edges=sum(map(len,graph.values()))//2)
    if () in clauses:
        diag['reason']='empty-clause';return dict(format=FORMAT,empty=True,order=[],messages=[]),diag
    order=prior.prior.prior.min_fill(graph,counts,order_limit)
    if order is None:diag.update(reason='order-limit',answer=None);return None,diag
    separators,children,buckets=prior.prior.prepare(clauses,graph,order,counts)
    proof=dict(format=FORMAT,empty=False,order=order,messages=[]);messages=proof['messages'];relations=[]
    spent=dict(work=0,storage=0,states=0);conversion_spent=0;reason='complete';blocked=None
    for i,v in enumerate(order):
        active,conversion=cnf_inputs(i,buckets,children,separators,messages,counts,conversion_limit-conversion_spent)
        if active is not None:conversion_spent+=conversion
        states=1 << (1+len(separators[i]))
        kind,proposal=choose(active,v,states,spent,limits,counts)
        if kind is None:
            reason='representation-limit';blocked=dict(index=i,table_states=states,conversion_blocked=active is None,conversion_required=conversion);break
        if kind=='clause':
            parts,charge=proposal;spent['work']+=charge;counts['mixed_reserved_clause_work']+=charge
            rows=[list(c) for c in prior.project(parts,counts)];spent['storage']+=sum(1+len(c) for c in rows)
            relation=None;is_empty=[] in rows
        else:
            spent['states']+=states;counts['mixed_reserved_table_states']+=states
            rows=make_table(i,order,separators,buckets,children,messages,relations,counts)
            relation={tuple(row) for row in rows};is_empty=not rows
        messages.append(dict(kind=kind,data=rows));relations.append(relation)
        if is_empty:reason='empty-message';break
    result=check(source,proof,counts)
    diag.update(reason=reason,answer=result['answer'],maximum_separator_size=max(map(len,separators),default=0),
        completed_messages=len(messages),clause_messages=sum(m['kind']=='clause' for m in messages),table_messages=sum(m['kind']=='table' for m in messages),
        retained_clause_units=spent['storage'],reserved_clause_work=spent['work'],reserved_table_states=spent['states'],
        retained_table_rows=sum(len(m['data']) for m in messages if m['kind']=='table'),conversion_units=conversion_spent,blocked=blocked,
        completed_owned_clauses=sum(map(len,buckets[:len(messages)])))
    return proof,diag
