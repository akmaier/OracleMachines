"""Reproduce the daily watch's bridge test. Run from the repository root."""
from itertools import combinations
from pathlib import Path
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments import measure_cnf_private_cycles as experiment

CHECKPOINT = ROOT / 'experiments/results/cnf-private-cycles'
rule, Meter = experiment.rule, experiment.packed.Meter


def optimum(n, edges, avoid=None):
    """Enumerate assignments directly on the full graph, optionally forbidding one vertex."""
    masks = [(1 << a) | (1 << b) for a,b in edges]
    return max(s.bit_count() for s in range(1 << n)
               if (avoid is None or not s & (1 << avoid)) and all(s & m != m for m in masks))


def check_bridge_formula():
    edges = list(combinations(range(4), 2))
    sides = []
    for mask in range(1 << len(edges)):
        graph = [e for i,e in enumerate(edges) if mask & (1 << i)]
        best = optimum(4, graph)
        sides.append((graph,best,best-optimum(4,graph,avoid=0)))
    counts = [0,0]
    for left,a,loss_a in sides:
        for right,b,loss_b in sides:
            graph = left + [(u+4,v+4) for u,v in right] + [(0,4)]
            loss = min(loss_a,loss_b)
            assert optimum(8,graph) == a+b-loss
            counts[loss] += 1
    return dict(graph_pairs=sum(counts), additive=counts[0], lose_one=counts[1])


def occupied(values, literal):
    return values[abs(literal)] == (literal > 0)


def rotate(matrix, rows, shift, values):
    """Transfer each row's signed truth values to its successor under a cycle rotation."""
    result = values.copy()
    for i, row in enumerate(rows):
        dest = rows[(i+shift) % len(rows)]
        for old,new in zip(matrix[row], matrix[dest]):
            result[abs(new)] = occupied(values,old) == (new > 0)
    return result


def witness(base, values):
    return dict(base, values=[values[n] for n in base['names']])


def audit(name, source, matrix, archived):
    assert experiment.rectangles.digest(source) == archived['source']
    assert archived['verdict'] == 'open'
    bridge = {-matrix[0][0], -matrix[11][0]}
    relaxed = [r for r in source if set(r) != bridge]
    assert len(relaxed)+1 == len(source)
    mode, proof = rule.propose(relaxed,Meter())
    verdict = rule.check(relaxed,proof,Meter())
    result = dict(source=archived['source'], bridge=sorted(bridge), relaxed_mode=mode)
    if verdict == 'sat':
        values = dict(zip(proof['names'],proof['values']))
        sides = [list(range(11)),list(range(11,22))]
        # Make the relaxed witness occupy both endpoints. On the repaired side
        # the odd path already requires its endpoint at full occupancy.
        for rows in sides:
            if not occupied(values, matrix[rows[0]][0]):
                assert not (name.endswith('repair') and rows[0]==0)
                offset = next(i for i,r in enumerate(rows) if occupied(values,matrix[r][0]))
                values = rotate(matrix,rows,-offset,values)
        conflict = witness(proof,values)
        assert rule.check(relaxed,conflict,Meter()) == 'sat'
        assert all(not occupied(values,literal) for literal in bridge)
        # One step moves an unoccupied neighbor into the right endpoint.
        values = rotate(matrix,sides[1],1,values)
        proof = witness(proof,values)
        result['relaxed_witness_violating_bridge'] = conflict
    else:
        assert proof['format'] == rule.FORMAT
        result['capacity'] = len(proof['groups'])+sum(len(c)//2 for c in proof['cycles'])
        result['demands'] = len(proof['demands'])
    meter = Meter()
    meter.reserve(rule.evidence_words(proof))
    result['verdict'] = rule.check(source,proof,meter)
    assert result['verdict'] == archived['expected']
    result.update(evidence=proof, cold_work=meter.work, cold_peak_words=meter.peak)
    return result


def main():
    spec = experiment.io.load(CHECKPOINT/'protocol.json')
    built = experiment.io.load(CHECKPOINT/'build.json')['cases']
    panel = spec['generated_sources']
    assert experiment.io.sha(panel['path']) == panel['sha256']
    with gzip.open(panel['path'],'rt') as stream:
        cases = json.load(stream)
    results = {}
    for i,(_,name,source,_) in enumerate(cases):
        if not name.startswith('rings-bridge-11-'):
            continue
        width = max(map(len,source))
        height = sum(len(row)==width for row in source)
        # The watch uses the public generator's layout and bridge location.
        # The cold checker only receives the archived signed CNF and evidence.
        matrix = experiment.old.old.control_matrix(height,width,spec['seed']+1+i//3)
        results[name] = audit(name,source,matrix,built[name])
    assert len(results)==3
    return dict(checkpoint=experiment.io.sha(CHECKPOINT/'checkpoint.json'),
                exhaustive=check_bridge_formula(), cases=results)


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, separators=(',',':')))
