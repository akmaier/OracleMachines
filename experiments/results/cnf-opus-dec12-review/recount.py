"""Run from the repository root. Recount the frozen ledgers and fresh review artifacts."""
from collections import Counter, defaultdict
from pathlib import Path
import json

root = Path("experiments/results")
review = Path(__file__).resolve().parent

def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

cold = read_rows(root / "w6-cold-union/run.jsonl")
sources = {r["id"]: r for r in cold}
assert len(sources) == len({r["sha256"] for r in cold}) == 3500
first = defaultdict(dict)
for row in read_rows(root / "x1-one-clock/run.jsonl"):
    assert row["policy"] not in first[row["id"]]
    assert row["truth"] is sources[row["id"]]["truth"]
    first[row["id"]][row["policy"]] = row
assert set(first) == set(sources)
pair = Counter()
for arms in first.values():
    assert len(arms) == 3
    a,b = arms["w6order"],arms["cdcl"]
    result = (a["result"]=="certified", b["result"]=="certified")
    key = {(True,True):"both",(True,False):"portfolio_only",(False,True):"cdcl_only",(False,False):"neither"}[result]
    pair[("SAT" if a["truth"] else "UNSAT") + "_" + key] += 1

frozen = read_rows(root / "x105-policy-v7/run.jsonl")
assert len(frozen) == len({(r["panel"],r["id"]) for r in frozen}) == 4675
w6 = {r["id"]:r for r in frozen if r["panel"]=="w6"}
assert set(w6) == set(sources)
remainder = [dict(id=i, truth=r["truth"], normalized_sha256=sources[i]["sha256"],
                  name=sources[i]["aliases"][0]["name"])
             for i,r in w6.items() if r["x105"]["result"]!="certified"]
counts = Counter()
for row in frozen:
    truth = {True:"SAT",False:"UNSAT",None:"unlabelled"}[row["truth"]]
    counts[truth+"_"+row["x105"]["result"]] += 1
    if row["panel"]=="w6":
        assert row["truth"] is sources[row["id"]]["truth"]
    if row["x105"]["result"] == "certified":
        assert row["x105"]["cpu"] <= 10

archived_mixes = {r["id"]:r for r in frozen if r["panel"]=="x102"}
mixes = read_rows(review / "mixes.jsonl")
bases = defaultdict(list)
proofs=0
for r in mixes:
    for arm in ("x99","x105"):
        assert r[arm]["result"] == archived_mixes[r["id"]][arm]["result"]
        if r[arm]["result"]=="certified":
            assert r[arm]["replayed"]
            proofs += 1
    bases[r["base"]].append(r)
assert len(mixes)==len(archived_mixes)==len({r["sha256"] for r in mixes})==80
assert len(bases)==20 and all(len(rs)==4 for rs in bases.values())
by_arm={}
for arm in ("x99","x105"):
    by_arm[arm]=dict(rows=sum(r[arm]["result"]=="certified" for r in mixes),
                     any=sum(any(r[arm]["result"]=="certified" for r in group) for group in bases.values()),
                     every=sum(all(r[arm]["result"]=="certified" for r in group) for group in bases.values()))
models=read_rows(review/"models.jsonl")
assert len(models)==72 and all(r["result"]==("model" if r["truth"] else "no placement") for r in models)
print(json.dumps(dict(reviewed="5b17ebe2",w6_pair=dict(pair),v7_presentation_counts=dict(counts),w6_remainder=remainder,
                      mixes=by_arm,rechecked_proofs=proofs,model_clauses=sum(r.get("clauses_checked",0) for r in models),
                      models=sum(r["result"]=="model" for r in models),negative_controls=sum(not r["truth"] for r in models)),
                 indent=1,sort_keys=True))
