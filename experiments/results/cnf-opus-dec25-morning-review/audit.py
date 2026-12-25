"""Reconcile B25-07 directly from recorded checks and content, without modifying deposits."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json
import tarfile

assert __debug__
root = Path("experiments/results")


def read(path):
    return json.loads((root / path).read_bytes())


archive = {r["source"]: r for r in read("u24-08-archive-table/archive_table.json")["rows"]}
assert len(archive) == len({r["id"] for r in archive.values()}) == 312
checks = list(read("cnf-opus-dec23-noon-review/replay.json")["records"].values())
checks += read("cnf-opus-dec24-noon-review/extra.json")
proofs = [json.loads(s) for s in (root / "cnf-opus-dec16-noon/proof-audit.jsonl").read_text().splitlines()]
for row in proofs:
    assert row["checked"] and archive[row["sha256"]]["id"] == row["id"]
    checks.append(dict(label="UNSAT", hashes=dict(cnf=row["sha256"], rup=row["proof_sha256"])))
timed = read("cnf-opus-dec23-evening-review/audit.json")["verified"]
alternates = [a["checked"] for a in read("cnf-opus-dec25-early-review/audit.json")["checked_alternatives"]]
assert (len(checks), len(timed), len(alternates)) == (324, 252, 6)


def group(rows):
    out = defaultdict(set)
    for r in rows:
        key = r["hashes"]["cnf"]
        assert r["label"] == archive[key]["verdict"]
        out[key].add(tuple(sorted(r["hashes"].items())))
    return out


replay, clock, answers = map(group, (checks, timed, checks + timed + alternates))
assert archive.keys() == replay.keys() == answers.keys()
assert len(clock) == 215
sizes = [sum(map(len, g.values())) for g in (replay, clock, answers)]
assert sizes == [316, 220, 326]
index = read("i22-05-aggregate-index/index.json")["rows"]
paths = {Path(hint.split("!")[0].removesuffix(" (gzip)")) for r in index for ref in r["refs"]
         for locations in ref.get("deposits", {}).values() for hint in locations}
assert len(paths) == 45
copies = defaultdict(set)
members = defaultdict(set)


def record(data, path, member=None):
    raw = gzip.decompress(data) if data.startswith(b"\x1f\x8b") else data
    digest = sha256(raw).hexdigest()
    copies[digest].add(str(path.relative_to(root)))
    members[digest].add((path, member))


for path in sorted(paths):
    if path.name.endswith((".tar.gz", ".tar", ".tgz")):
        with tarfile.open(path, "r|*") as t:
            for item in t:
                if item.isfile():
                    record(t.extractfile(item).read(), path, item.name)
    else:
        record(path.read_bytes(), path)


# A single missing file breaks one set iff it is the sole holder of any role.
# A file breaks all sets iff it occurs in the intersection of those dependencies.
def required(key):
    assert all(copies[d] for role, d in key)
    return {f for role, d in key if len(copies[d]) == 1 for f in copies[d]}


some, every, answer, measured = "a particular replay", "every replay", "every checked answer", "every timed set"
expected = read("b25-07-wider-omissions/omissions.json")
details = {}
losses = defaultdict(lambda: defaultdict(list))
for h, r in archive.items():
    rid = r["id"]
    deps = [required(k) for k in replay[h]]
    by_type = {some: set.union(*deps), every: set.intersection(*deps),
               answer: set.intersection(*(required(k) for k in answers[h])),
               measured: set.intersection(*(required(k) for k in clock[h])) if h in clock else set()}
    assert bool(r["timed"]) == (h in clock)
    for kind, files in by_type.items():
        assert sorted(files) == expected["originals"].get(rid, {}).get(kind, [])
        for f in files:
            losses[f][kind].append(r["verdict"])
    if by_type[answer]:
        details[rid] = {f: sorted({role for k in answers[h] for role, d in k if copies[d] == {f}})
                        for f in sorted(by_type[answer])}
assert details.keys() == {r["id"] for r in expected["answer_loss"]}
for r in expected["answer_loss"]:
    assert sorted(details[r["id"]]) == r["lost_when_omitting"]
table = {r["file"]: r for r in expected["table"]}
assert table.keys() == losses.keys()
for f, counts in losses.items():
    for kind in (some, every, answer, measured):
        v = counts[kind]
        assert table[f][kind] == dict(n=len(v), SAT=v.count("SAT"), UNSAT=v.count("UNSAT"))
bare = {r["id"]: sorted(details.get(r["id"], {}).values()) for r in proofs}
totals = Counter((r["id"] in details, h in clock, r["verdict"]) for h, r in archive.items())
digests = {v for r in checks for v in r["hashes"].values()}
other_path = {d for d in digests if len(members[d]) > 1}
other_file = {d for d in digests if len(copies[d]) > 1}
assert other_file <= other_path
inventory = read("b25-03-replay-inventory/inventory.json")["summary"]
assert len(other_path) == inventory["read_digests_with_identical_bytes_elsewhere_in_45"]
result = dict(checks=len(checks), distinct_replay_timed_all=sizes, deposits=len(paths),
              replay_reads=sum(len(r["hashes"]) for r in checks),
              replay_digests=len(digests), replay_digests_at_several_paths=len(other_path),
              replay_digests_at_several_deposits=len(other_file),
              duplicate_paths_in_one_deposit=sorted(other_path - other_file),
              files_affecting_any_replay_or_timing=len(losses),
              answer_loss_per_file={f: len(d[answer]) for f, d in losses.items() if d[answer]},
              originals_by_number_of_critical_files=dict(Counter(len(details.get(r["id"], {}))
                                                               for r in archive.values())),
              affected_by_timing_and_label=[dict(affected=a, timed=t, label=l, originals=n)
                                            for (a, t, l), n in sorted(totals.items())],
              bare_proof_critical_roles=bare, critical_roles=details)
print(json.dumps(result, indent=2, sort_keys=True))
