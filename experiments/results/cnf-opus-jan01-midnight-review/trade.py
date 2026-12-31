"""Replay W31-01 after quotienting global sign flips in each placement.
Run python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.trade.
"""
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments import claude_w31_01_trade as trade

original = trade.killed_sets
table, classify = trade.tab, trade.cid


@lru_cache(maxsize=16384)
def signature(rows, mask):
    return classify(table(rows,list(mask)),list(mask))


def distinct(src, placements, cap, strict):
    # The same sign change is applied at all nodes. No two unit slots
    # refer to the same position in a completed model.
    groups = {}
    for i,(slots,permutation) in enumerate(placements):
        neg = {-r[0] for r in slots if len(r)==1 and r[0]<0}
        key = tuple(tuple(-l if abs(l) in neg else l for l in r) for r in slots)
        groups[key,permutation] = groups.get((key,permutation),0) | 1<<i
    trade.tab = lambda rows,xs: signature(tuple(rows),tuple(xs))
    trade.cid = lambda code,xs: code
    try:
        killed = original(src,list(groups),cap,strict)
        return {sum(v for j,v in enumerate(groups.values()) if mask>>j&1) for mask in killed}
    finally:
        trade.tab,trade.cid = table,classify


def run():
    old = trade.OUT
    trade.killed_sets = distinct
    try:
        with TemporaryDirectory() as tmp:
            trade.OUT = Path(tmp)
            assert trade.main()==0
            saved = (old/'trade.json').read_bytes()
            assert (trade.OUT/'trade.json').read_bytes()==saved
            assert all(row['relaxed_holds'] and row['fixed_slot_fails']
                       for row in json.loads(saved)['lemma'].values())
            print("byte-identical",len(json.loads(saved)['lemma']))
    finally:
        trade.killed_sets,trade.OUT = original,old


if __name__=="__main__":
    run()
