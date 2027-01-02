"""Compare all 76 attachments, replay every upper tree, and audit Q02-02."""
from collections import Counter
import json
from pathlib import Path
from .layouts import candidate, check, classes, path, record

here = Path(__file__).parent


def run():
    previous = path.verify()
    saved = json.loads((here.parent/"q02-02-endpoint/endpoint.json").read_text())
    suite = list(classes())
    assert len(set(suite)) == len(suite) == 76
    scores, trees = {}, {}
    histogram, projected = Counter(), Counter()
    check.work.clear()
    excluded = Counter()
    for i,ext in enumerate(suite):
        for a,c in path.models:
            rows = record(ext,a,c)
            name = path.key((a,c),str(i))
            strict = candidate(rows,True)
            local = strict or candidate(rows,False)
            for label,t in (("local",local), ("strict",strict)):
                if t is not None:
                    check.check(rows,label=="strict",t)
                else:
                    excluded[label] += 1
            if strict or local:
                trees[name] = dict(rule="strict" if strict else "local", tree=local)
            scores[name] = [1 if local else 2,1 if strict else 2]
        for j,label in enumerate(("local","strict")):
            vector = {m: scores[path.key(m,str(i))][j] for m in path.models}
            histogram[label+" "+"".join(map(str,vector.values()))] += 1
            for fibre in path.fibres.values():
                spectrum = "".join(map(str,sorted({vector[m] for m in fibre})))
                projected[label+" "+spectrum] += 1
            if j:
                assert vector[1,-1] <= vector[1,1]
            else:
                assert vector[1,-1] == vector[-1,-1] == 1
    work = dict(check.work)
    check.work.clear()
    left = set(suite)
    for entry in saved["table"]:
        ext = tuple(map(tuple,entry["attachment"]))
        left.remove(ext)
        for k,c in [("plus_plus",1),("plus_minus",-1)]:
            if k not in entry:
                assert c==-1 and entry["plus_plus"]["strict"]==2
                continue
            result = entry[k]
            rows = record(ext,1,c)
            assert list(map(list,rows)) == result["rows"]
            assert check.check(rows,True,result["tree"]) == result["strict"]
            assert scores[path.key((1,c),str(suite.index(ext)))][1] == result["strict"]
    assert left == {tuple(map(tuple,x)) for x in saved["undecided"]} and len(left)==33
    names = list(map(str,range(len(suite))))
    comparisons = {}
    for mode,n in [("new",names),("combined",names+list(path.base|path.more))]:
        for j,label in enumerate(("local","strict")):
            comparisons[mode+" "+label] = path.compare(scores|previous,n,j)
    assert sum(projected.values())==2*76*9
    return dict(classes=suite, scores=scores, order=path.models, histogram=histogram,
                projected=projected, comparisons=comparisons, exclusions=excluded,
                replay=work, opus=dict(check.work), certificates=trees)


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
