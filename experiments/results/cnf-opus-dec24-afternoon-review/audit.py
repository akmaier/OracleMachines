"""Reconcile archived log positions and replay the disputed files. No solving or retiming."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import runpy
import subprocess

if not __debug__:
    raise RuntimeError("Enable assertions for this review")

R = Path("experiments/results")
saved = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
read = saved["read"]


def pinned(rev, path):
    blob = subprocess.check_output(["git", "show", f"{rev}:{path}"])
    assert blob == path.read_bytes()
    return blob


def timing_rows():
    rows = {}
    for path, meta in read("p24-03-serial-trace/serial_trace.json")["logs"].items():
        blob = pinned(meta["result_commit"], R / path)
        if path.endswith(".jsonl"):
            for line, text in enumerate(blob.splitlines(), 1):
                rows[f"{path} line {line} $"] = json.loads(text, parse_float=Decimal)
            continue
        root = json.loads(blob, parse_float=Decimal)
        for field, part in root.items():
            prefix = field if isinstance(part, list) else field + ".rows"
            for i, row in enumerate(part if isinstance(part, list) else part["rows"]):
                rows[f"{path} $.{prefix}[{i}]"] = row
    assert len(rows) == 480
    return rows


def producer(row, batch):
    if batch == "K20-21":
        return f"{row['name']}_{row['run']}"
    if batch == "K20-22":
        return row["id"]
    if batch == "T19-23":
        return f"{row['id']}_{row['run']}"
    if "pair" in row:
        return f"{row['id']}_p{row['pair']}_{row['arm']}"
    return f"{row['id']}__{row['arm']}"


def check_model(src, ref):
    bodies = {role: saved["payload"](locs[-1]) for role, locs in ref["deposits"].items()}
    saved["verify"](src, "SAT", bodies, ref["roles"])
    return set(json.loads(bodies["model.json"])["true"])


def check_partition(timed):
    claims = read("s24-08-reconcile/reconcile.json")
    ledger = read("r24-08-portable-reconcile/reconcile.json")["originals"]
    matched = read("cnf-opus-dec24-noon-review/audit.json")["matches"]
    full = {x["source"] for x in matched if x["complete"]}
    logged = {x["source"] for x in matched}
    classes = {h: "complete" if h in full else "partial" for h in logged}
    names = {"complete": "witness digest, every witness file identified",
             "partial": "witness digest, not every witness file identified"}
    for path, prefix in [("s24-03-input-rows/input_rows.json", "input digest: "),
                         ("s24-04-remaining-scope/scope.json", "neither: ")]:
        report = read(path)
        assert not classes.keys() & report["originals"].keys()
        for src, row in report["originals"].items():
            classes[src] = row["best"]
            names[row["best"]] = prefix + row["best"]
    assert classes.keys() == ledger.keys() and len(classes) == 312
    counts = {}
    for group, sources, field in [
        ("archive", ledger, "identification_per_original"),
        ("timed", timed, "identification_of_timed_originals"),
    ]:
        counts[group] = {}
        for kind in sorted(set(classes.values())):
            numbers = Counter(ledger[h]["verdict"] for h in sources if classes[h] == kind)
            counts[group][kind] = dict(total=sum(numbers.values()), SAT=numbers["SAT"], UNSAT=numbers["UNSAT"])
        assert {names[k]: v for k, v in counts[group].items()} == claims[field]
    assert counts["timed"]["table only"] == dict(total=199, SAT=114, UNSAT=85)
    assert {h for h in timed if classes[h] == "table only"} == {
        row["source"] for row in read("p24-08-unknowns/unknowns.json")["calls"] if row["run"] == "K20-22"}
    return counts


def compare():
    rows = timing_rows()
    calls = read("p24-08-unknowns/unknowns.json")["calls"]
    w6 = {r["id"]: r["bytes_sha256"] for r in map(json.loads, (R / "x251-php-table/w6/run.jsonl").read_bytes().splitlines())}
    r19 = {r["name"]: r["sha256"] for r in read("r19-08-skyscrapers9/manifest.json")}
    code = pinned("ad0395385", Path("experiments/claude_t19_15_23.py")).decode()
    assert "run=j" in code and "certs, f'{i}_{j}'" in code
    index = defaultdict(list)
    for r in read("i22-05-aggregate-index/index.json")["rows"]:
        for x in r["refs"]:
            if len(x["roles"]) > 1:
                assert x["roles"]["cnf"] == r["source"]
                index[r["source"], x["call"]].append(x)
    replayed = {(r["run"], r["call"]): r["hashes"]
                for r in read("cnf-opus-dec23-evening-review/audit.json")["verified"]}
    matches = {(r["source"], r["run"], r["call"]): r
               for r in read("cnf-opus-dec24-noon-review/audit.json")["matches"]}
    strict, weak, tags = set(), Counter(), set()
    by_label, by_tag, missing = Counter(), Counter(), Counter()
    ambiguous, attached, complete = [], {}, []
    originals = {}
    for c in calls:
        at, src, batch, label = c["at"], c["source"], c["run"], c["call"]
        row = rows[at]
        assert batch == ("T19-23" if at.startswith("t19-15-23/") else at[:6].upper())
        assert src == (w6[row["id"]] if "id" in row else r19[row["name"]])
        assert row["result"] == "certified" and row["replay"] in ("model:ok", "cert:ok")
        assert row.get("cpu", row.get("worker_cpu")) + row["checker_cpu"] <= 10
        verdict = "SAT" if row["replay"] == "model:ok" else "UNSAT"
        assert originals.setdefault(src, verdict) == verdict == c["verdict"]
        tag = producer(row, batch)
        if batch == "T19-23":
            assert label == f"{row['id']}__{row['arm']}" and tag != label
        else:
            assert tag == label
        tags.add((batch, tag))
        weak[src, batch, label] += 1
        candidates = index[src, label]
        by_label[len(candidates)] += 1
        by_tag[len(index[src, tag])] += 1
        bundles = {tuple(sorted(x["roles"].items())) for x in candidates}
        if len(bundles) > 1:
            assert len(candidates) == 2 and row["id"] == "02156"
            a, b = [check_model(src, x) for x in candidates]
            ambiguous.append(dict(source=src, differing_variables=len(a ^ b),
                                  models={x["run"]: x["roles"]["model.json"] for x in candidates}))
        own = [x for x in index[src, tag] if x["run"] == batch]
        assert len(own) <= 1
        if own:
            assert own[0]["roles"] == replayed[batch, tag]
            strict.add((batch, tag))
        else:
            missing[batch] += 1
            assert len(candidates) == 4 and len(bundles) == 1
            assert all(x["run"] != batch for x in candidates)
            if src not in attached:
                check_model(src, candidates[0])
                attached[src] = dict(model=candidates[0]["roles"]["model.json"],
                                     other_runs=sorted(x["run"] for x in candidates), positions=[])
            attached[src]["positions"].append(at)
        match = matches.get((src, batch, tag))
        if match:
            assert match["digest"] == row["witness_sha256"] == own[0]["roles"][match["kind"]]
            if match["complete"]:
                complete.append(at)
    assert len(calls) == len({c["at"] for c in calls}) == len(tags) == 282
    assert Counter(weak.values()) == {1: 257, 5: 5}
    assert len(strict) == 252 and strict == set(replayed)
    assert by_label == {1: 40, 2: 202, 4: 40} and by_tag == {0: 25, 1: 40, 2: 202, 4: 15}
    assert missing == {"T19-23": 25, "K20-20": 5}
    assert len(attached) == 5 and all(len(x["positions"]) == 6 for x in attached.values())
    assert len(ambiguous) == 1 and ambiguous[0]["differing_variables"] == 5
    assert Counter(originals.values()) == {"SAT": 123, "UNSAT": 92}
    s8 = read("s24-08-reconcile/reconcile.json")
    assert sorted(complete) == s8["same_invocation"]["complete_and_timed"]["positions"]
    assert len(complete) == 6
    return dict(positions=len(calls), batch_and_producer_tag=len(tags), comparison_keys=len(weak),
                matching_index_references=len(strict), missing_by_batch=missing,
                multiplicity_source_and_comparison_label=by_label,
                multiplicity_source_and_producer_tag=by_tag, ambiguous=ambiguous,
                unsupported_attachments=attached, complete_and_timed=sorted(complete),
                timed_originals=Counter(originals.values()), identification=check_partition(originals))


print(json.dumps(compare(), sort_keys=True, indent=2))
