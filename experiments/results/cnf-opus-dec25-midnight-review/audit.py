"""Read-only comparison of U24 tables with archived bytes and log records."""
import csv
import gzip
import hashlib
import json
import re
import tarfile
from collections import Counter, defaultdict
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")


def read(p):
    return json.loads((R / p).read_bytes())


data = read("u24-08-archive-table/archive_table.json")["rows"]
store = read("u24-06-storage/storage.json")
calls = read("cnf-opus-dec23-evening-review/audit.json")["verified"]


@lru_cache(None)
def log(name):
    if name.endswith(".jsonl"):
        return [json.loads(s) for s in (R / name).read_bytes().splitlines()]
    return read(name)


def resolve(spec):
    name, path = spec.split(" [", 1)[0].split(" ", 1)
    obj = log(name)
    if path.startswith("line "):
        _, line, path = path.split()
        obj = obj[int(line) - 1]
    assert re.fullmatch(r"\$(?:\.[\w-]+|\[\d+\])*", path), spec
    for field, idx in re.findall(r"\.([\w-]+)|\[(\d+)\]", path):
        obj = obj[field] if field else obj[int(idx)]
    return obj


def copies():
    lengths = {}
    count = Counter()
    physical = 0
    selected = {h for r in calls for h in r["hashes"].values()}

    def add(blob):
        if blob.startswith(b"\x1f\x8b"):
            blob = gzip.decompress(blob)
        h = hashlib.sha256(blob).hexdigest()
        if h in selected:
            assert lengths.setdefault(h, len(blob)) == len(blob)
            count[h] += 1

    for p in store["per_container"]:
        path = R / p
        physical += path.stat().st_size
        if p.endswith(".tar.gz"):
            with tarfile.open(path, "r|gz") as t:
                for item in t:
                    if item.isfile():
                        add(t.extractfile(item).read())
        else:
            add(path.read_bytes())
    assert lengths.keys() == selected
    stats = dict(raw_bytes=physical, copies=Counter(count.values()),
                 logical_copies=sum(n * lengths[d] for d, n in count.items()),
                 distinct=sum(lengths.values()),
                 reference_bytes=sum(lengths[h] for r in calls for h in r["hashes"].values()))
    return stats, lengths


def accounting():
    stats, lengths = copies()
    assert stats["copies"] == {1: 36, 2: 451}
    assert stats["raw_bytes"] == store["tracked"]["file_bytes"]
    assert stats["logical_copies"] == store["stored"]["logical_bytes_of_stored_copies"]
    assert stats["reference_bytes"] == store["logical"]["all_with_repetition"]
    assert stats["distinct"] == store["logical"]["all_distinct"]
    grouped = defaultdict(list)
    refs, once = Counter(), Counter()
    seen = set()
    for r in calls:
        grouped[tuple(sorted(r["hashes"].items()))].append((r["run"], r["call"]))
        for role, h in r["hashes"].items():
            refs[role] += lengths[h]
            if h not in seen:
                once[role] += lengths[h]
                seen.add(h)
    assert refs == store["logical"]["bytes_with_repetition"]
    assert once == store["logical"]["bytes_distinct"]
    assert len(grouped) == 220
    stats["one_per_set"] = sum(lengths[h] for group in grouped for _, h in group)
    assert stats["one_per_set"] == store["file_sets"]["bytes_one_per_set"]
    stats["difference_by_role"] = refs - once

    # Start with file groups from the earlier replay, then look up raw CPU fields.
    positions = {(r["batch"], r["producer_tag"]): r["position"]
                 for r in read("t24-02-positions-table/positions.json")["table"]}
    cpu, seen_positions = Counter(), {}
    for group, keys in grouped.items():
        if len(keys) == 1:
            continue
        label = "SAT" if "model.json" in dict(group) else "UNSAT"
        for key in keys:
            pos = positions[key]
            row = resolve(pos)
            assert key[0] in {"D17-01", "D17-02", "S19-02", "K20-21"}
            assert row["replay"] == {"SAT": "model:ok", "UNSAT": "cert:ok"}[label]
            assert pos not in seen_positions
            seen_positions[pos] = Decimal(str(row["checker_cpu"]))
            cpu[label] += seen_positions[pos]
    check = read("u24-07-check-cost/check_cost.json")
    assert len(seen_positions) == 46 and seen_positions == {
        r["position"]: Decimal(r["checker_cpu"]) for r in check["readings"]}
    stats["serial_checker_seconds"] = {k: format(v, ".3f") for k, v in cpu.items()}
    assert stats["serial_checker_seconds"] == check["shared_sets"]["by_verdict"]
    stats["total_checker_seconds"] = format(sum(cpu.values()), ".3f")
    assert stats["total_checker_seconds"] == check["shared_sets"]["checker_cpu_total"]
    return stats


def archive():
    original = {r["source"]: r["verdict"]
                for r in read("l22-04-selection-reconcile/selection.json")["rows"]}
    assert len(original) == len(data) == 312
    assert {r["source"]: r["verdict"] for r in data} == original
    noon = read("cnf-opus-dec24-noon-review/audit.json")
    witness = Counter((r["source"], r["digest"]) for r in noon["matches"])
    positions = {x["position"]: x for x in read("t24-08-position-provenance/provenance.json")["positions"]}
    tier = ["digest in own row", "pre-call table and check",
            "worker digest in its witness, measured later", "intended path only"]
    with (R / "u24-08-archive-table/archive_table.csv").open(newline="") as stream:
        table = list(csv.DictReader(stream))
    assert len(table) == len(data)
    levels, links, different, verified = Counter(), Counter(), {}, Counter()
    for r, line in zip(data, table):
        h = r["source"]
        for field in ("id", "source", "verdict", "timed", "strongest_class", "qualifying_class"):
            assert line[field] == (str(r[field]) if r[field] is not None else "")
        active = r["qualifying_records"]
        assert bool(active) == r["timed"]
        for kind in ("strongest", "qualifying"):
            values = r[kind + "_records"]
            assert len(values) == int(line[kind + "_records"])
            assert (values[0] if values else "") == line["first_" + kind + "_record"]
        best = r["strongest_class"]
        assert r["strongest_records"]
        for s in r["strongest_records"]:
            obj = resolve(s)
            if best.startswith("witness"):
                witness[h, obj] -= 1
                links["witness"] += 1
            elif best.startswith("input"):
                assert obj == h
                links["input"] += 1
            else:
                assert isinstance(obj, dict)
                if "id" in obj:
                    assert obj["id"] == r["id"]
                links["indirect"] += 1
        if best == "input digest: producing row":
            # A single record beside multiple arm outcomes belongs to the enclosing input.
            files = {s.split()[0].split("/")[0] for s in r["strongest_records"]}
            if files <= {"k20-13-base-gate", "cnf-opus-dec16-noon"}:
                levels["enclosing"] += 1
            else:
                assert files & {"k20-20-exit-records", "d17-01-ag1-repeats", "r19-02-low-load"}
                levels["call"] += 1

        if active:
            evidence = {}
            for pos in active:
                entry = positions.pop(pos)
                assert entry["source"] == h and entry["verdict"] == r["verdict"]
                row = resolve(pos)
                assert row["result"] == "certified"
                assert row["replay"] == {"SAT": "model:ok", "UNSAT": "cert:ok"}[r["verdict"]]
                elapsed = Decimal(str(row.get("worker_cpu", row.get("cpu")))) + Decimal(str(row["checker_cpu"]))
                assert elapsed <= 10
                evidence[pos] = entry["input"]
                if entry["input"] == tier[0]:
                    assert row.get("sha256", row.get("exit", {}).get("last_event", {}).get("sha256")) == h
            top = min(evidence, key=lambda a: tier.index(evidence[a]))
            assert evidence[top] == r["qualifying_class"]
            verified[r["timing"]] += 1
            if evidence[active[0]] != evidence[top]:
                different[r["id"]] = dict(first=active[0], supporting=top)
    assert not positions and all(v == 0 for v in witness.values())
    assert verified == {"serial": 16, "pooled": 199}
    assert levels == {"enclosing": 62, "call": 8}
    assert set(different) == {"02583", "02871", "02895"}
    return dict(strongest_links=links, producing_row=levels, timed=verified, first_link_differs=different)


def exits():
    rows = log("k20-20-exit-records/runs.jsonl")
    counts = Counter((r["exit"]["cls"], r["exit"]["returncode"]) for r in rows)
    assert counts == {("final", 0): 7, ("final", -24): 2, ("deadline", -24): 29}
    late = []
    for line, row in enumerate(rows, 1):
        if row["exit"]["returncode"] == -24 and row["exit"]["cls"] == "final":
            assert row["replay"] == "cert:ok" and row["total_cpu"] > 10
            late.append(dict(line=line, id=row["id"], cpu=row["total_cpu"]))
    as9 = log("t19-15-23/run.json")["T19-15"]
    kinds = Counter(r["result"] for r in as9)
    assert kinds == {"certified": 60, "timeout": 12}
    return dict(final_then_signal=late, as9=kinds)


print(json.dumps(dict(storage=accounting(), archive=archive(), exits=exits()), indent=2, sort_keys=True))
