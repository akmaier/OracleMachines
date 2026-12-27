"""Check which differences the E27 total check can detect in isolated copies."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

assert __debug__
r = Path("experiments/results")
d = json.loads((r / "e27-08-record/manifest.json").read_bytes())
files = d["files"]
assert len(files) == 55 and len(d["revisions"]) == 9


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


objects = {}
for ref in d["revisions"]:
    commit, path = ref.split(":", 1)
    objects[git("rev-parse", commit)] = "commit"
    objects[git("rev-parse", commit + "^{tree}")] = "tree"
    for parent in Path(path).parents:
        if parent.parts:
            objects[git("rev-parse", commit + ":" + str(parent))] = "tree"
    obj = git("rev-parse", ref)
    objects[obj] = git("cat-file", "-t", obj)
assert Counter(objects.values()) == {"commit": 9, "tree": 36, "blob": 9}
# Supply no HEAD commit, index, working-tree dependencies or object alternates from this checkout.
def manifest(root):
    data = {}
    for p in root.rglob("*"):
        if p.is_file():
            b = p.read_bytes()
            data[str(p.relative_to(root))] = dict(bytes=len(b), blob=sha1(b"blob %d\0" % len(b) + b).hexdigest())
    return data


with TemporaryDirectory() as tmp:
    work = Path(tmp) / "reader copy"
    db = Path(tmp) / "history.git"
    git("init", "--bare", "-q", str(db))
    for name in files:
        dest = work / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(name, dest)
    assert manifest(work) == files
    pack = subprocess.check_output(["git", "pack-objects", "--stdout"], input=("\n".join(sorted(objects))+"\n").encode())
    subprocess.run(["git", "--git-dir", str(db), "index-pack", "--stdin"], input=pack,
                   stdout=subprocess.PIPE, check=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON"))}
    env.update(GIT_DIR=str(db), GIT_NO_LAZY_FETCH="1")
    assert not (db / "index").exists()
    assert subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=work, env=env).returncode
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)

    from concurrent.futures import ThreadPoolExecutor

    cases = {
        "complete": (),
        "wrong_total_both": ("total",),
        "wrong_split_both": ("swap",),
        "split_removed_one": ("blank", "one"),
        "split_removed_both": ("blank",),
        "row_removed_one": ("drop", "one"),
        "row_removed_both": ("drop",),
        "row_duplicated_both": ("repeat",),
        "missing_source": ("missing",),
        "missing_and_wrong_total": ("missing", "total"),
    }

    def verify(case):
        root = Path(tmp) / case
        shutil.copytree(work, root)
        edits = cases[case]
        if "missing" in edits:
            (root / r / "u24-08-archive-table/archive_table.json").unlink()
        for directory in ("e27-08-record", "d27-08-record"):
            if directory == "d27-08-record" and "one" in edits:
                continue
            path = root / r / directory / "record.csv"
            text = path.read_text()
            line, = [x for x in text.splitlines(keepends=True) if x.startswith("ledger,checked originals,")]
            assert ",312,169,143,given," in line and text.count(",positions,332,,,") == 1
            if "total" in edits:
                text = text.replace(",positions,332,,,", ",positions,333,,,")
            elif "drop" in edits:
                text = text.replace(line, "")
            elif "repeat" in edits:
                text = text.replace(line, line + line)
            elif "swap" in edits:
                text = text.replace(line, line.replace(",169,143,", ",143,169,"))
            elif "blank" in edits:
                blank = line.replace(",169,143,given,", ",,,unavailable (blank),")
                text = text.replace(line, blank.replace(",fresh,fresh,", ",fresh,unavailable (blank),"))
            path.write_text(text)

        before = manifest(root)
        proc = subprocess.run([sys.executable, "-B", "-m", "experiments.claude_e27_08_record", "--check"],
                              cwd=root, env=env, text=True, capture_output=True)
        assert before == manifest(root) and not proc.stderr
        lines = proc.stdout.splitlines()
        assert "D27-05 lists: ok" in proc.stdout
        required = 0 if case == "complete" else 2 if case == "missing_source" else 1
        outcome = dict(exit=proc.returncode, required=required, detected=proc.returncode == required,
                       files=len(before), lines=lines)
        print(case, proc.returncode, file=sys.stderr, flush=True)
        return outcome

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(zip(cases, pool.map(verify, cases)))
    assert not (db / "index").exists()
    assert set(git("--git-dir", str(db), "cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname)").splitlines()) == set(objects)
    assert all(results[k]["detected"] for k in ("complete", "wrong_total_both", "wrong_split_both",
                                               "row_duplicated_both", "missing_source"))
print(json.dumps(dict(files=len(files), historical_objects=Counter(objects.values()), cases=results,
                      missed=sorted(k for k, v in results.items() if not v["detected"])), sort_keys=True, indent=2))
