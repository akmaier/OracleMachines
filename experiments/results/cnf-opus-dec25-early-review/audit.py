"""Audit existing files and replay alternate witnesses for the A25 single-file claims."""
from collections import Counter, defaultdict
import csv
import contextlib
import io
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tarfile

if not __debug__:
    raise RuntimeError("Enable assertions for the review")

R = Path("experiments/results")
replay = runpy.run_path(str(R / "cnf-opus-dec23-noon-review/replay.py"))
read = replay["read"]


def contents(index):
    files = {Path(loc.removesuffix(" (gzip)").split("!")[0])
             for original in index for ref in original["refs"]
             for locs in ref.get("deposits", {}).values() for loc in locs}
    assert len(files) == 45
    where = defaultdict(set)
    bodies = {}

    def add(blob, name):
        if blob.startswith(b"\x1f\x8b"):
            blob = gzip.decompress(blob)
        h = sha256(blob).hexdigest()
        where[h].add(name)
        assert bodies.setdefault(h, blob) == blob

    for p in sorted(files):
        name = str(p.relative_to(R))
        if p.name.endswith((".tar.gz", ".tgz", ".tar")):
            with tarfile.open(p, "r|*") as t:
                for m in t:
                    if m.isfile():
                        add(t.extractfile(m).read(), name)
        else:
            add(p.read_bytes(), name)
    return {str(p.relative_to(R)) for p in files}, where, bodies


def file_set(roles):
    return tuple(sorted(roles.items()))


def dependencies(keys, where):
    # For one file to break a set, it must be the sole location of some role.
    return set().union(*(where[h] for _, h in keys if len(where[h]) == 1))


def check_links():
    # The midnight reader resolves both JSON and JSONL paths from the original logs.
    with contextlib.redirect_stdout(io.StringIO()):
        resolve = runpy.run_path(str(R / "cnf-opus-dec25-midnight-review/audit.py"))["resolve"]
    originals = {r["source"]: r for r in read("u24-08-archive-table/archive_table.json")["rows"]}
    links = read("a25-02-record-links/links.json")["links"]
    for field in ("qualifying", "strongest"):
        assert Counter(x["link"] for x in links[field]) == Counter(
            link for r in originals.values() for link in r[field + "_records"])
    unresolved = [r for r in links["strongest"] if not r["ok"]]
    assert len(unresolved) == 5 and all(r["link"].startswith("k20-13-") for r in unresolved)
    with (R / "a25-01-auditable-table/archive_table_links.csv").open(newline="") as f:
        table = list(csv.DictReader(f))
    assert len(table) == len(originals) == 312
    exceptions = {}
    for r in table:
        h = r["source"]
        orig = originals[h]
        support = r["first_supporting_record"]
        assert orig["timed"] == bool(support)
        if support:
            assert resolve(support) == (h if support.endswith(".sha256") else orig["id"])
            assert any(support.startswith(x + ".") for x in orig["qualifying_records"])
        if r["first_link_supports_class"] == "False":
            assert not support.startswith(r["first_qualifying_record"] + ".")
            exceptions[r["id"]] = support
    assert set(exceptions) == {"02583", "02871", "02895"}
    sources = read("a25-03-source-location/locations.json")["rows"]
    for row in sources:
        assert row["digest_fields"] and all(resolve(path.removesuffix(" (file header)")) == row["source"] for path in row["digest_fields"])
        for parent in row["enclosing_rows"]:
            assert len([k for k in resolve(parent["row"]) if k.startswith("v7")]) == 2
    assert len(sources) == 71 and sum(bool(r["enclosing_rows"]) for r in sources) == 62
    raw = [resolve(r["link"]) for r in links["qualifying"]]
    exits = Counter(r.get("exit", {}).get("returncode", "unknown") for r in raw)
    assert exits == {0: 5, "unknown": 277}
    return dict(corrected_links=exceptions, qualifying_exits=dict(clean=exits[0], unknown=exits["unknown"]),
                unresolved=sorted(x["id"] for x in unresolved))


def review():
    index = read("i22-05-aggregate-index/index.json")["rows"]
    files, where, bodies = contents(index)
    archive = read("u24-08-archive-table/archive_table.json")["rows"]
    labels = {r["source"]: r["verdict"] for r in archive}
    names = {r["source"]: r["id"] for r in archive}
    trials = read("cnf-opus-dec23-evening-review/audit.json")["verified"]
    timed = defaultdict(set)
    for r in trials:
        h = r["hashes"]["cnf"]
        assert r["label"] == labels[h]
        timed[h].add(file_set(r["hashes"]))
    sets = set().union(*timed.values())
    assert len(trials) == 252 and len(timed) == 215 and len(sets) == 220
    assert {r["source"] for r in archive if r["timed"]} == timed.keys()
    assert {file_set(r["roles"]) for r in read("a25-06-single-file/single_file.json")["rows"]} == sets
    digests = {h for k in sets for _, h in k}
    copies = Counter(len(where[h]) for h in digests)
    assert copies == {1: 36, 2: 451}
    standalone = Counter(len(set.intersection(*(where[h] for _, h in k))) for k in sets)
    assert standalone == {0: 4, 1: 18, 2: 198}

    lost = {h: set.intersection(*(dependencies(k, where) for k in ks)) for h, ks in timed.items()}
    vulnerable = {h: paths for h, paths in lost.items() if paths}
    assert len(set(h[:16] for h in timed)) == len(timed)
    expected = read("a25-07-missing-file/missing.json")["omissions"]
    assert {r["file"] for r in expected} == files and len(expected) == 45
    for row in expected:
        p = row["file"]
        affected = {h for h, paths in lost.items() if p in paths}
        assert sorted(h[:16] for h in affected) == row["originals_lost_ids"]
        assert Counter(labels[h] for h in affected) == row["originals_lost"]
        assert sum(p in dependencies(k, where) for k in sets) == row["sets_lost"]

    # Widen only the answer check. Keep the 220 sets and timings fixed.
    other = defaultdict(dict)
    for r in index:
        h = r["source"]
        if h not in vulnerable:
            continue
        assert labels[h] == r["label"]
        for x in r["refs"]:
            if len(x["roles"]) > 1:
                k = file_set(x["roles"])
                if k not in sets:
                    assert not x["historical"] and not x["timeout"]
                    other[h].setdefault(k, (x["run"], x["call"], "v11"))
    for t in read("k22-04-dec14-index/index.json")["trials"]:
        h = t["original_sha256"]
        if h in vulnerable and t["completed"]:
            assert labels[h] == t["label"] == "UNSAT"
            k = file_set({"cnf": h, "cert.json": t["witness_sha256"]})
            assert k not in sets
            other[h].setdefault(k, ("Dec14", t["member"], "v11"))

    independent = []
    remaining = {}
    for h, paths in sorted(vulnerable.items()):
        still = set(paths)
        for k, (run, call, version) in sorted(other[h].items()):
            payload = {role: bodies[digest] for role, digest in k}
            checked = replay["verify"](h, labels[h], payload, dict(k), version)
            survives = paths - dependencies(k, where)
            still -= survives
            independent.append(dict(id=names[h], source=h, checked=checked, run=run, call=call,
                                    survives_when_omitted=sorted(survives),
                                    locations={role: sorted(where[digest]) for role, digest in k}))
        if still:
            remaining[h] = sorted(still)

    def totals(items):
        return dict(originals=len(items), verdicts=Counter(labels[h] for h in items),
                    file_input_pairs=sum(map(len, items.values())))

    assert totals(vulnerable) == dict(originals=17, file_input_pairs=21, verdicts={"SAT": 9, "UNSAT": 8})
    assert totals(remaining) == dict(originals=14, file_input_pairs=16, verdicts={"SAT": 8, "UNSAT": 6})
    assert len(independent) == 6 and sum(len(r["survives_when_omitted"]) for r in independent) == 5
    return dict(links=check_links(), files=len(files), digests=len(digests), copies=copies, sets_by_complete_file_count=standalone,
                timed_only=totals(vulnerable), with_alternatives=totals(remaining),
                originals_with_alternative_for_every_loss=sorted(names[h] for h in vulnerable.keys() - remaining.keys()),
                checked_alternatives=independent,
                details=[dict(id=names[h], source=h, verdict=labels[h], timed_loss=sorted(paths),
                              answer_loss=remaining.get(h, [])) for h, paths in sorted(vulnerable.items())])


print(json.dumps(review(), sort_keys=True, indent=2))
