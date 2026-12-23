"""N23-08: the scope of M23-08's source search, made explicit, for the six recorded source digests (AG1 ledger
sha256 of the sources behind the six name-only proofs). Read only, at the pinned tree PIN (this row's base); no
scratch or host path is read, and nothing found outside the tracked tree can earn credit.
Scopes, each searched by bytes (rehash) or by text, and reported separately:
  archives      every member of every tracked .tar / .tar.gz / .tgz / .zip (18 archives) is rehashed, whatever its
                name (aliases included); a member that is itself gzip is also rehashed decompressed (one level);
  loose cnf     every tracked *.cnf, *.cnf.gz, *.cnf.xz file (gzip decompressed) is rehashed;
  addressed     every tracked file whose basename starts with a 64-hex digest equal to one of the six is rehashed
                (content-addressed stores);
  manifests     every tracked text file that names one of the six digests (`git grep -l -F` at the pin), with the
                JSON objects around each mention classified: a mention with a member / path / location field is an
                index entry whose target is then checked by bytes; others are mentions only;
  names         tracked paths whose basename is <id>.cnf / <id>.cnf.gz or the source's name (from the ledger) +
                .cnf[.gz], whatever their bytes.
Outcome per digest: 'bytes located' (a tracked file or member rehashes to it), 'filename only' (a tracked path has
the expected name but other bytes), 'named in an index, bytes not located', 'mentioned only', 'not found'.
Exclusions are counted: tracked .gz files that are not cnf, not archives and not digest-addressed (not decompressed;
their names are checked), nested archives below one level, and non-regular archive members.
Output: experiments/results/n23-08-source-scope/scope.json.
Run from the repository root: python3 -m experiments.claude_n23_08_source_scope
Written by Opus (Claude Opus 5.5) for todo.md task N23-08.
"""
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import zipfile

R = Path('experiments/results')
OUT = R / 'n23-08-source-scope'
ARCH = re.compile(r'\.(tar|tar\.gz|tgz|zip)$')
CNF = re.compile(r'\.cnf(\.gz|\.xz)?$')
HEX = re.compile(r'^([0-9a-f]{64})')
PIN = 'ee1cb1eceb6acfd74f6adc1bf145d6aae09e5282'   # this row's base


def git(*a, binary=False):
    p = subprocess.run(['git', *a], capture_output=True)
    if p.returncode not in (0, 1):
        raise RuntimeError(p.stderr.decode())
    return p.stdout if binary else p.stdout.decode()


def blob(pin, path):
    return git('cat-file', 'blob', f'{pin}:{path}', binary=True)


def digests_of(data, name):
    """sha256 of the bytes and, for gzip, of the decompressed bytes"""
    out = {sha256(data).hexdigest(): 'raw'}
    if data[:2] == b'\x1f\x8b':
        try:
            out[sha256(gzip.decompress(data)).hexdigest()] = 'gunzip'
        except (OSError, EOFError):
            pass
    return out


def main():
    pin = PIN
    files = json.loads((R / 'm23-08-name-only-proofs/proofs.json').read_bytes())['files']
    targets = {f['ledger']['sha256']: dict(id=f['id'], name=f['ledger']['name'], proof=f['file']) for f in files}
    assert len(targets) == 6
    tree = git('ls-tree', '-r', '-l', pin).splitlines()
    entries = []
    for line in tree:
        meta, path = line.split('\t', 1)
        mode, kind, obj, size = meta.split()
        entries.append((path, kind, size))
    paths = [p for p, k, _ in entries if k == 'blob']
    hits = defaultdict(list)
    scope = Counter()
    excluded = Counter()
    # archives
    for p in (p for p in paths if ARCH.search(p)):
        data = blob(pin, p)
        scope['archives'] += 1
        members = []
        if p.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for i in z.infolist():
                    if i.is_dir():
                        continue
                    members.append((i.filename, z.read(i)))
        else:
            with tarfile.open(fileobj=io.BytesIO(data)) as t:
                for m in t:
                    if not m.isfile():
                        excluded['non-regular archive members'] += 1
                        continue
                    members.append((m.name, t.extractfile(m).read()))
        for name, b in members:
            scope['archive members'] += 1
            if ARCH.search(name):
                excluded['nested archives below one level'] += 1
            for h, how in digests_of(b, name).items():
                if h in targets:
                    hits[h].append(dict(scope='archive member', path=f'{p}!{name}', how=how))
    # loose cnf and digest-addressed files
    for p in paths:
        base = p.rsplit('/', 1)[-1]
        m = HEX.match(base)
        loose = bool(CNF.search(p))
        addressed = bool(m) and m.group(1) in targets
        if not (loose or addressed):
            if p.endswith('.gz') and not ARCH.search(p):
                excluded['other tracked .gz files (not decompressed; names checked)'] += 1
            continue
        scope['loose cnf files' if loose else 'digest-addressed files'] += 1
        data = blob(pin, p)
        if p.endswith('.xz'):
            import lzma
            data = lzma.decompress(data)
        for h, how in digests_of(data, p).items():
            if h in targets:
                hits[h].append(dict(scope='loose cnf' if loose else 'digest-addressed', path=p, how=how))
    # names
    names = defaultdict(list)
    for h, t in targets.items():
        want = {f"{t['id']}.cnf", f"{t['id']}.cnf.gz", f"{t['name']}.cnf", f"{t['name']}.cnf.gz"}
        for p in paths:
            if p.rsplit('/', 1)[-1] in want:
                names[h].append(p)
    # text mentions
    pats = [a for h in targets for a in ('-e', h)]
    hitfiles = sorted(x.split(':', 1)[1] for x in git('grep', '-l', '-F', '-I', *pats, pin).splitlines())
    texts = {p: blob(pin, p).decode(errors='replace') for p in hitfiles}
    mentions = {h: [p for p in hitfiles if h in texts[p]] for h in targets}
    scope['text files searched (git grep -I at the pin)'] = sum(1 for _ in paths)
    index_like = {}
    for h, ms in mentions.items():
        rows = []
        for p in ms:
            text = texts[p]
            ctx = []
            for mm in re.finditer(h, text):
                window = text[max(0, mm.start() - 300): mm.end() + 300]
                keys = sorted(set(re.findall(r'"([a-z_]*(?:path|member|location|file|files|deposit|object)[a-z_]*)"\s*:', window)))
                ctx.append(keys)
            rows.append(dict(path=p, occurrences=len(ctx), location_keys_nearby=sorted({k for c in ctx for k in c})))
        index_like[h] = rows
    result = {}
    for h, t in targets.items():
        located = [x for x in hits[h]]
        named = [p for p in names[h] if not any(x['path'] == p for x in located)]
        idx = [r for r in index_like[h] if r['location_keys_nearby']]
        outcome = ('bytes located' if located else 'filename only' if named else
                   'named in an index, bytes not located' if idx else 'mentioned only' if mentions[h] else 'not found')
        result[h] = dict(t, outcome=outcome, bytes_located=located, same_name_other_bytes=named,
                         text_mentions=index_like[h], scratch_path_used=False)
    summ = dict(pin=pin, digests=len(targets), outcomes={h[:12]: (r['id'], r['outcome']) for h, r in result.items()},
                by_outcome=dict(Counter(r['outcome'] for r in result.values())), scope=dict(scope), excluded=dict(excluded),
                tracked_blobs=len(paths))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summ, digests=result), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
