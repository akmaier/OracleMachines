"""Recount archived I22 records and verify indexed file bytes. Run from repository root."""
import gzip
import json
import subprocess
import tarfile
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

R = Path("experiments/results")


def lines(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def deposits():
    rows = json.loads((R / "i22-05-aggregate-index/index.json").read_text())["rows"]
    assert len(rows) == len({row["source"] for row in rows}) == 307
    locations, earlier, added, timeout = {}, set(), set(), set()
    counts, credited = Counter(), {}
    for row in rows:
        first = []
        for record in row["refs"]:
            source = record["ref"].split("/")[0]
            counts[source] += 1
            roles = record["roles"]
            assert roles.keys() == record["deposits"].keys()
            assert roles["cnf"] == row["source"]
            for role, digest in roles.items():
                paths = record["deposits"][role]
                assert paths
                for path in paths:
                    assert locations.setdefault(path, digest) == digest
            key = tuple(sorted(roles.items()))
            if record["timeout"]:
                timeout.add(key)
            else:
                stage = {"h22-02-crosswalk": 255, "i22-02-format-ledger": 297,
                         "cnf-opus-dec16-noon": 305}[source]
                first.append(stage)
                (earlier if stage == 255 else added).add(key)
        assert row["stage"] == min(first, default="excluded: timeout only")
        if first:
            credited[row["source"]] = row["label"]
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"))
    archives = defaultdict(dict)
    for path, digest in locations.items():
        name, sep, member = path.partition("!")
        name = name.removesuffix(" (gzip)")
        assert name in tracked
        if sep:
            archives[name][member] = digest
        else:
            data = Path(name).read_bytes()
            if name.endswith(".gz"):
                data = gzip.decompress(data)
            assert sha256(data).hexdigest() == digest, path
    for name, needed in archives.items():
        seen = set()
        with tarfile.open(name, "r|gz") as archive:
            for info in archive:
                if info.name in needed:
                    assert info.isfile() and info.name not in seen
                    assert sha256(archive.extractfile(info).read()).hexdigest() == needed[info.name]
                    seen.add(info.name)
        assert seen == needed.keys()
    copies = Counter(locations.values())
    done = earlier | added
    assert (len(earlier), len(added), len(done), len(timeout - done)) == (285, 65, 346, 3)
    assert (len(copies), len(locations), len(credited)) == (723, 1275, 305)
    return credited, dict(references=counts, locations=len(locations), digests=len(copies),
        repeated_digests=sum(c > 1 for c in copies.values()), archives=len(archives),
        members=sum(map(len, archives.values())), completed_sets=len(done),
        shared_sets=len(earlier & added), timeout_on_completed=len(timeout & done),
        timeout_only=sum(len(k) > 1 for k in timeout - done),
        source_only=sum(len(k) == 1 for k in timeout - done), credited=Counter(credited.values()))


def x253(credited):
    rows = json.loads((R / "i22-01-x253-table/table.json").read_text())["rows"]
    ledger = json.loads((R / "i22-02-format-ledger/ledger.json").read_text())
    unique = {(b["archive"], b["member"]): b for b in ledger}
    assert len(unique) == len(ledger) == 92
    assert len({r["sha256"] for r in rows}) == len(rows) == 208
    for path in {b["archive"] for b in ledger}:
        with tarfile.open(path) as archive:
            names = archive.getnames()
            assert len(set(names)) == len(names)
            assert all(Path(n).name == n for n in names)
            for entry in ledger:
                if entry["archive"] != path:
                    continue
                witness = archive.extractfile(entry["member"]).read()
                assert sha256(witness).hexdigest() == entry["witness_sha256"]
                data = json.loads(witness)
                assert data["cnf_sha256"] == entry["original_sha256"]
                assert data["format"] == entry["format"]
                if entry["proof_sha256"]:
                    proof = archive.extractfile(entry["proof_member"]).read()
                    assert sha256(proof).hexdigest() == entry["proof_sha256"]
    cells, unmatched, proofs = Counter(), Counter(), set()
    for r in rows:
        h = r["sha256"]
        verdicts = set()
        for b in r["bundles"]:
            entry = unique.pop((b["archive"], b["member"]))
            assert entry["original_sha256"] == h
            assert all(entry[k] == b[k] for k in ("witness_sha256", "proof_sha256", "format"))
            verdicts.add(b["verdict"])
            if b["proof_sha256"]:
                proofs.add(b["proof_sha256"])
        if r["rup"]:
            p = r["rup"]
            assert p["source_sha256"] == h and p["positive"]
            assert p["sat_control_rejected"] and p["bare_empty_rejected"]
            proofs.add(p["proof_sha256"])
            verdicts.add("UNSAT")
        assert verdicts == ({credited[h]} if h in credited else set())
        calls = [c for c in r["aj5"] if c["result"] == "certified"]
        if verdicts:
            assert {c["answer"] for c in calls} <= verdicts
        elif calls:
            unmatched.update(c["replay"] for c in calls)
        cells[("checked" if verdicts else "unchecked") +
              ("_reported" if calls else "_miss")] += 1
    assert not unique and len(proofs) == 15
    return dict(cells=cells, unchecked_replay_strings=unmatched,
                distinct_proofs=len(proofs), flat_archives=len({b["archive"] for b in ledger}))


def bindings():
    identity = json.loads((R / "i22-08-x260-panel-identity/identity.json").read_text())
    hashes = {}
    for group, panel in identity["manifests"].items():
        for path in panel["selected"]:
            keys = set()
            for item in lines(path):
                if group == "x246":
                    name = f"{item['enc']}_{item['k']}_{item['n']}"
                elif item["family"] == "wphp":
                    name = item["id"]
                else:
                    continue
                key = group + ":" + name
                assert key not in keys
                keys.add(key)
                assert hashes.setdefault(key, item["sha256"]) == item["sha256"]
                assert identity["keys"][key]["sha256"] == hashes[key]
                if "truth" in item:
                    assert identity["keys"][key]["truth"] == item["truth"]
            assert len(keys) == panel["panel_items"]
    assert len(hashes) == len(set(hashes.values())) == 270
    return hashes


def ok(record, limit=False):
    assert record["result"] in ("timeout", "certified")
    return record["result"] == "certified" and (not limit or record["cpu"] <= 10)


def cells(first, limit=False):
    return Counter(("both", "candidate", "reference", "neither")[2 * (not ok(c, limit))
                   + (not ok(r, limit))] for c, r in first.values())


def panels(hashes):
    ledgers = [
        ("X255 grid", "x255-canon-shape-first/grid-run1", "v7k22c"),
        ("X255", "x255-canon-shape-first", "v7k22c"),
        ("X259", "x259-split-gated", "v7k22d"),
        ("X260", "x260-lazy-split", "v7k22e")]
    pairs, discordant, truth = Counter(), set(), {}
    history, firsts, ledger_counts = defaultdict(list), {}, {}
    for name, folder, arm in ledgers:
        runs = defaultdict(dict)
        for row in lines(R / folder / "panels.jsonl"):
            key = row["set"] + ":" + row["id"]
            digest = hashes[key]
            assert truth.setdefault(digest, row["truth"]) == row["truth"]
            c, r = row[arm], row["v7k22g"]
            for receipt in (c, r):
                if ok(receipt):
                    assert receipt["replay"] == ("model:ok" if row["truth"] else "cert:ok")
            assert row["run"] not in runs[key]
            runs[key][row["run"]] = c, r
            history[key].append((name, row["run"], c, r))
        first = firsts[name] = {k: v[""] for k, v in runs.items()}
        for k, (c, r) in first.items():
            pairs[arm, hashes[k]] += 1
            diff = ok(c) != ok(r)
            if diff:
                discordant.add(k)
            assert set(runs[k]) == ({"", "_r0", "_r1"} if diff else {""})
        ledger_counts[name] = dict(first=cells(first), worker_10s=cells(first, True),
                                   rows=sum(map(len, runs.values())))
    assert Counter(pairs.values()) == {1: 720, 2: 90}
    assert {h for (arm, h), n in pairs.items() if n == 2 and arm == "v7k22c"} == {
        hashes[k] for k in firsts["X255 grid"]}
    grid_repeats = Counter()
    for key, old in firsts["X255 grid"].items():
        assert list(map(ok, old)) == list(map(ok, firsts["X255"][key]))
        for arm, index in (("candidate", 2), ("reference", 3)):
            by_run = [{event[1]: event[index] for event in history[key] if event[0] == name}
                      for name in ("X255 grid", "X255")]
            assert by_run[0].keys() == by_run[1].keys()
            for run, receipt in by_run[0].items():
                grid_repeats[arm + "_same_status"] += ok(receipt) == ok(by_run[1][run])
                grid_repeats[arm + "_same_cpu"] += receipt["cpu"] == by_run[1][run]["cpu"]
    x260 = {k for k, (c, r) in firsts["X260"].items() if ok(c) and not ok(r)}
    assert len(x260) == 3
    reports, pooled = {}, defaultdict(Counter)
    for key, events in history.items():
        label = "SAT" if truth[hashes[key]] else "UNSAT"
        for scope in ("first", "all"):
            trials = [ev for ev in events if scope == "all" or not ev[1]]
            candidate = {n for n, _, c, _ in trials if ok(c, True)}
            reference = any(ok(r, True) for _, _, _, r in trials)
            bucket = pooled[scope + "_" + label]
            bucket["any_candidate"] += bool(candidate)
            bucket["reference"] += reference
            bucket["any"] += bool(candidate or reference)
            bucket["neither"] += not (candidate or reference)
            bucket["unique_to_X260_candidate"] += candidate == {"X260"} and not reference
        successes = sorted(r["cpu"] for _, _, _, r in events if ok(r))
        if key in x260:
            assert all(ok(c) and not ok(r) for n, _, c, r in events if n == "X260")
        if key in x260 or 0 < len(successes) < len(events):
            reports[key] = dict(digest=hashes[key], x260_candidate_only=key in x260,
                reference_trials=len(events), reference_success_cpu=successes,
                earlier_candidate_first=[n for n, run, c, _ in events
                                         if not run and n != "X260" and ok(c)])
    return dict(first_rows=sum(pairs.values()), distinct_candidate_input_pairs=len(pairs),
        selective_rows=sum(map(len, history.values())) - sum(pairs.values()),
        selectively_repeated_inputs=len(discordant), by_ledger=ledger_counts,
        exceptions=reports, pooled_worker_10s=pooled, repeated_grid_rows=grid_repeats,
        inputs=Counter("SAT" if t else "UNSAT" for t in truth.values()))


def w6(credited, hashes):
    snapshots, result = {}, {}
    for folder in ("x255-canon-shape-first", "x260-lazy-split"):
        rows = lines(R / folder / "w6/run.jsonl")
        by_id = {row["id"]: (row["bytes_sha256"], row["truth"]) for row in rows}
        assert len(rows) == len(by_id) == len({h for h, t in by_id.values()}) == 3500
        if snapshots:
            assert agreed == by_id
        agreed = by_id
        pairs = snapshots[folder] = {r["id"]: (r["v7k18a"], r["v7k17"]) for r in rows}
        result[folder] = dict(first=cells(pairs), worker_10s=cells(pairs, True),
            union_worker_10s=Counter("SAT" if agreed[i][1] else "UNSAT"
                                     for i, pair in pairs.items() if any(ok(q, True) for q in pair)))
    a, b = snapshots.values()
    assert not set(hashes.values()) & {h for h, _ in agreed.values()}
    result["reference_changed"] = sorted(i for i in a if ok(a[i][1]) != ok(b[i][1]))
    result["credited"] = Counter(credited[h] for h, _ in agreed.values() if h in credited)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so that byte checks are enabled.")
    credited, summary = deposits()
    hashes = bindings()
    assert not set(credited) & set(hashes.values())
    print(json.dumps(dict(deposits=summary, x253=x253(credited),
                          panels=panels(hashes), w6=w6(credited, hashes)),
                     indent=2, sort_keys=True))
