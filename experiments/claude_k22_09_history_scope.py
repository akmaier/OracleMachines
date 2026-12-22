"""K22-09: the scope of J22-09's joined history scan, checked stream by stream.
J22-09 joined 14 split gzip files (tracked as <dir>/history.gz.part-NNNN) and byte-scanned them. Here, for each:
  parts       the tracked parts against the manifest beside them (history.parts.json, format cnf-history-parts-v1):
              names in order 0000.. without gaps, each part's size and sha256, no unlisted part;
  compressed  the joined bytes: size and sha256 against the manifest's compressed_bytes / compressed_sha256;
  expanded    the gzip stream decompressed through EOF member by member: number of gzip members, trailing bytes, the
              last member's ISIZE trailer (size mod 2^32), expanded size and sha256 against database_bytes / _sha256;
  header      the SQLite header (first 100 bytes): magic, page size, page count x page size = expanded size, encoding,
              schema format, freelist pages, whether the in-header size is valid (change counter = version-valid-for);
  schema      the expanded database written to a temporary file (one at a time, deleted after) and opened read-only
              (mode=ro, immutable=1): sqlite_schema, row counts, and for every column of every table, over its first
              1,000 rows: declared and stored types, text lengths, whole values that are 64 hex digits, 32-byte
              BLOBs, 64-hex runs inside values by case, and JSON keys naming a digest -- read-only evidence of how
              digests are stored (a sample, not a scan of all rows).
An inert database (temporary, page size 512) then shows what a contiguous text search -- J22-09's hits_in, 64-hex runs
in any case -- can and cannot see: lower- and upper-case hex text, a 32-byte BLOB, a hex digest split across an overflow
page boundary, a deleted row left in free space, and a base64 form; each against the SQL truth.
Compressed and expanded byte totals are kept separate.
Output: experiments/results/k22-09-history-scope/scope.json.
Run from the repository root: python3 -m experiments.claude_k22_09_history_scope     (about 20 min)
Written by Opus (Claude Opus 5.5) for todo.md task K22-09.
"""
import base64
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import struct
import subprocess
import tempfile
import zlib

import experiments.claude_j22_09_negative_scope as N9
from experiments.claude_j22_09_negative_scope import hits_in

R = Path('experiments/results')
OUT = R / 'k22-09-history-scope'
J9 = R / 'j22-09-negative-scope/parts.json'
CHUNK = 8 << 20


def header(h):
    page = struct.unpack('>H', h[16:18])[0]
    page = 65536 if page == 1 else page
    change, count, freelist = struct.unpack('>I', h[24:28])[0], struct.unpack('>I', h[28:32])[0], struct.unpack('>I', h[36:40])[0]
    valid_for = struct.unpack('>I', h[92:96])[0]
    return dict(magic=h[:16] == b'SQLite format 3\x00', page_size=page, page_count=count, freelist_pages=freelist,
                in_header_size_valid=change == valid_for and count > 0, text_encoding={1: 'UTF-8', 2: 'UTF-16le', 3: 'UTF-16be'}.get(struct.unpack('>I', h[56:60])[0]),
                schema_format=struct.unpack('>I', h[44:48])[0], sqlite_version_number=struct.unpack('>I', h[96:100])[0])


def expand(parts, dbfile):
    """stream-decompress the joined parts into dbfile; returns members, sizes, digests, trailing bytes, last ISIZE"""
    hc, he = sha256(), sha256()
    comp = exp = members = 0
    d = zlib.decompressobj(31)
    trailing, first, open_member = 0, b'', False
    with open(dbfile, 'wb') as f:
        for p in parts:
            with open(p, 'rb') as fp:
                while True:
                    buf = fp.read(CHUNK)
                    if not buf:
                        break
                    comp += len(buf)
                    hc.update(buf)
                    while buf:
                        open_member = True
                        out = d.decompress(buf)
                        if out:
                            if len(first) < 100:
                                first += out[:100 - len(first)]
                            exp += len(out)
                            he.update(out)
                            f.write(out)
                        if d.eof:
                            members += 1
                            open_member = False
                            buf = d.unused_data
                            d = zlib.decompressobj(31)
                            if buf and buf[:2] != b'\x1f\x8b':
                                trailing += len(buf)
                                buf = b''
                        else:
                            buf = b''
    # the last member's ISIZE: the final 4 bytes of the joined stream
    with open(parts[-1], 'rb') as fp:
        fp.seek(-4, 2)
        last_isize = struct.unpack('<I', fp.read(4))[0]
    return dict(compressed_bytes=comp, compressed_sha256=hc.hexdigest(), expanded_bytes=exp, expanded_sha256=he.hexdigest(),
                gzip_members=members, trailing_bytes=trailing, ends_at_member_boundary=not open_member, last_isize=last_isize,
                isize_matches=last_isize == exp % (1 << 32)), first


def schema(dbfile):
    """sqlite_schema, row counts, and per table the stored types of every column over its first 1,000 rows, with how
    digest-like text appears in them: whole values that are 64 hex digits, 64-hex runs inside values (by case), and
    for JSON payloads the keys that name a digest"""
    con = sqlite3.connect(f'file:{dbfile}?mode=ro&immutable=1', uri=True)
    try:
        objs = con.execute("select type, name, tbl_name, sql from sqlite_schema order by type, name").fetchall()
        tables = {}
        for t, name, _, _ in objs:
            if t != 'table' or name.startswith('sqlite_'):
                continue
            cols = [(c[1], c[2]) for c in con.execute(f'pragma table_info("{name}")')]
            rows = con.execute(f'select * from "{name}" limit 1000').fetchall()
            per = {}
            for i, (cname, ctype) in enumerate(cols):
                vals = [r[i] for r in rows]
                texts = [v for v in vals if isinstance(v, str)]
                runs = Counter()
                for v in texts:
                    for m in re.finditer(r'[0-9a-fA-F]{64,}', v):
                        s = m.group()
                        runs['lower' if s == s.lower() else 'upper' if s == s.upper() else 'mixed'] += 1
                keys = Counter()
                for v in texts:
                    if v[:1] in '{[':
                        try:
                            doc = json.loads(v)
                        except ValueError:
                            continue
                        stack = [doc]
                        while stack:
                            x = stack.pop()
                            if isinstance(x, dict):
                                keys.update(k for k in x if re.search(r'sha|digest|hash', k, re.I))
                                stack.extend(x.values())
                            elif isinstance(x, list):
                                stack.extend(x)
                lens = [len(v) for v in texts]
                per[cname] = dict(declared=ctype, sampled=len(vals), stored_types=dict(Counter(type(v).__name__ for v in vals)),
                                  text_length=[min(lens), max(lens)] if lens else None,
                                  whole_value_64_hex=sum(bool(re.fullmatch(r'[0-9a-fA-F]{64}', v)) for v in texts),
                                  blob_32_bytes=sum(isinstance(v, bytes) and len(v) == 32 for v in vals),
                                  hex64_runs_by_case=dict(runs), json_values=sum(v[:1] in '{[' for v in texts),
                                  json_digest_keys=dict(keys))
            tables[name] = dict(rows=con.execute(f'select count(*) from "{name}"').fetchone()[0], columns=per)
        return dict(objects=[dict(type=t, name=n, table=tb, sql=s) for t, n, tb, s in objs], tables=tables)
    finally:
        con.close()


def inert():
    """what contiguous text search sees in a SQLite file, against SQL"""
    D = sha256(b'inert digest').hexdigest()
    N9.init([D])

    def match(v):
        """the digest in any of the stored forms used below, decided from the value SQL returns"""
        if isinstance(v, bytes):
            return v == bytes.fromhex(D)
        if D in v.lower():
            return True
        try:
            return base64.b64decode(v, validate=True) == bytes.fromhex(D)
        except ValueError:
            return False
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        def make(name, setup):
            p = Path(tmp) / f'{name}.sqlite3'
            con = sqlite3.connect(p)
            con.execute('pragma page_size=512')
            con.execute('pragma secure_delete=off')
            setup(con)
            con.commit()
            con.close()
            data = p.read_bytes()
            con = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
            sql = any(match(v) for v, in con.execute('select v from t'))
            con.close()
            h = hits_in(data)
            rows.append(dict(case=name, sql_finds=sql, text_search_finds=D in h, cases=sorted(h.get(D, [])),
                             raw_32_bytes_in_file=bytes.fromhex(D) in data, file_bytes=len(data)))
        make('lower-case hex TEXT', lambda c: (c.execute('create table t(v)'), c.execute('insert into t values (?)', (D,))))
        make('upper-case hex TEXT', lambda c: (c.execute('create table t(v)'), c.execute('insert into t values (?)', (D.upper(),))))
        make('32-byte BLOB', lambda c: (c.execute('create table t(v)'), c.execute('insert into t values (?)', (bytes.fromhex(D),))))
        make('base64 TEXT', lambda c: (c.execute('create table t(v)'), c.execute('insert into t values (?)', (base64.b64encode(bytes.fromhex(D)).decode(),))))
        # a hex digest across an overflow page boundary. SQLite fills overflow pages completely and keeps the remainder
        # local, so page boundaries sit at fixed distances from the END of the value: the suffix length is varied
        for k in range(0, 2048):
            p = Path(tmp) / 'probe.sqlite3'
            if p.exists():
                p.unlink()
            con = sqlite3.connect(p)
            con.execute('pragma page_size=512')
            con.execute('create table t(v)')
            con.execute('insert into t values (?)', ('x' * 600 + D + 'y' * k,))
            con.commit()
            con.close()
            if D not in hits_in(p.read_bytes()):
                break
        make(f'hex TEXT split by an overflow page pointer (suffix {k} bytes)',
             lambda c: (c.execute('create table t(v)'), c.execute('insert into t values (?)', ('x' * 600 + D + 'y' * k,))))
        def deleted(c):
            c.execute('create table t(v)')
            c.execute('insert into t values (?)', (D,))
            c.execute('insert into t values (?)', ('other',))
            c.commit()
            c.execute('delete from t where v = ?', (D,))
        make('deleted row (secure_delete off)', deleted)
    return dict(digest=D, rows=rows)


def main():
    j9 = {r['split_file']: r for r in json.loads(J9.read_bytes())['rows']}
    tracked = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0')
    groups = {}
    for p in tracked:
        m = re.fullmatch(r'(.*)\.part-(\d{4})', p)
        if m:
            groups.setdefault(m.group(1), []).append(p)
    assert sorted(groups) == sorted(j9) and len(groups) == 14
    rows = []
    with tempfile.TemporaryDirectory(dir=os.environ.get('K22_09_TMP')) as tmp:
        for base, ps in sorted(groups.items()):
            ps.sort()
            man = json.loads((Path(base).parent / 'history.parts.json').read_bytes())
            listed = [x['path'] for x in man['parts']]
            part_checks = []
            for i, p in enumerate(ps):
                b = Path(p).read_bytes()
                x = man['parts'][i] if i < len(man['parts']) else None
                part_checks.append(dict(path=p, index_ok=p.endswith(f'.part-{i:04}'), bytes=len(b), sha256_ok=bool(x) and sha256(b).hexdigest() == x['sha256'],
                                        bytes_ok=bool(x) and len(b) == x['bytes'], listed_at_same_position=bool(x) and x['path'] == p))
            dbfile = Path(tmp) / 'db.sqlite3'
            ex, first = expand(ps, dbfile)
            hd = header(first)
            sc = schema(dbfile)
            dbfile.unlink()
            rows.append(dict(split_file=base, manifest=str(Path(base).parent / 'history.parts.json'), format=man.get('format'),
                             parts=len(ps), parts_listed=len(listed), parts_tracked_equal_listed=ps == listed,
                             part_checks=part_checks, all_parts_ok=all(c['index_ok'] and c['sha256_ok'] and c['bytes_ok'] and c['listed_at_same_position'] for c in part_checks),
                             compressed=dict(bytes=ex['compressed_bytes'], sha256=ex['compressed_sha256'],
                                             matches_manifest=ex['compressed_bytes'] == man['compressed_bytes'] and ex['compressed_sha256'] == man['compressed_sha256'],
                                             matches_j22_09=ex['compressed_bytes'] == j9[base]['joined_bytes']),
                             expanded=dict(bytes=ex['expanded_bytes'], sha256=ex['expanded_sha256'],
                                           matches_manifest=ex['expanded_bytes'] == man['database_bytes'] and ex['expanded_sha256'] == man['database_sha256']),
                             gzip=dict(members=ex['gzip_members'], trailing_bytes=ex['trailing_bytes'], last_isize=ex['last_isize'], isize_matches=ex['isize_matches']),
                             sqlite_header=dict(hd, size_from_header=hd['page_size'] * hd['page_count'],
                                                header_size_equals_expanded=hd['page_size'] * hd['page_count'] == ex['expanded_bytes']),
                             schema=sc))
            print(base, ex['compressed_bytes'], ex['expanded_bytes'], hd['magic'], flush=True)
    rep = {}
    for r in rows:
        for tn, tb in r['schema']['tables'].items():
            for cn, c in tb['columns'].items():
                e = rep.setdefault(f'{tn}.{cn}', dict(declared=c['declared'], stored_types=Counter(), whole_value_64_hex=0, blob_32_bytes=0,
                                                       hex64_runs_by_case=Counter(), json_digest_keys=Counter(), files=0))
                e['files'] += 1
                e['stored_types'].update(c['stored_types'])
                e['hex64_runs_by_case'].update(c['hex64_runs_by_case'])
                e['json_digest_keys'].update(c['json_digest_keys'])
                e['whole_value_64_hex'] += c['whole_value_64_hex']
                e['blob_32_bytes'] += c['blob_32_bytes']
    ine = inert()
    summ = dict(split_files=len(rows), parts=sum(r['parts'] for r in rows),
                all_parts_ok=all(r['all_parts_ok'] and r['parts_tracked_equal_listed'] for r in rows),
                compressed_bytes_total=sum(r['compressed']['bytes'] for r in rows),
                expanded_bytes_total=sum(r['expanded']['bytes'] for r in rows),
                compressed_match_manifest=sum(r['compressed']['matches_manifest'] for r in rows),
                expanded_match_manifest=sum(r['expanded']['matches_manifest'] for r in rows),
                gzip_members=dict(Counter(r['gzip']['members'] for r in rows)), trailing_bytes=sum(r['gzip']['trailing_bytes'] for r in rows),
                isize_matches=sum(r['gzip']['isize_matches'] for r in rows),
                sqlite_magic=sum(r['sqlite_header']['magic'] for r in rows),
                header_size_equals_expanded=sum(r['sqlite_header']['header_size_equals_expanded'] for r in rows),
                page_sizes=dict(Counter(r['sqlite_header']['page_size'] for r in rows)),
                freelist_pages=sum(r['sqlite_header']['freelist_pages'] for r in rows),
                encodings=dict(Counter(r['sqlite_header']['text_encoding'] for r in rows)),
                schemas_distinct=len({json.dumps(r['schema']['objects']) for r in rows}),
                column_representations=rep,
                inert=[dict(case=x['case'], sql=x['sql_finds'], text_search=x['text_search_finds'], raw_bytes=x['raw_32_bytes_in_file']) for x in ine['rows']])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'scope.json').write_text(json.dumps(dict(summary=summ, inert=ine, files=rows), indent=1) + '\n')
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
