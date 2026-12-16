# dedupe-reclaim

Find duplicate files by size and SHA-256 digest, then report how many bytes you could reclaim. It is aimed at directories such as rotated nginx logs, where copies often share a size and content but live under different names.

## Quick start

```bash
python -m dedupe.cli ~/logs/nginx --min-bytes 4096
```

Sample output:

```text
Scanned 18 files
2 copies x 1048576 bytes  reclaim 1048576 bytes
  /home/me/logs/nginx/access.log.1
  /home/me/logs/nginx/access.log.1.copy
Reclaimable: 1048576 bytes across 1 groups
```

Use `--json` when another script needs to inspect the groups:

```bash
python -m dedupe.cli ~/logs/nginx --min-bytes 4096 --json
```

## How it works

1. Walk the target path, skipping hidden directories, symlinks, and empty files.
2. Record every remaining file's size and SHA-256 digest in a SQLite table.
3. Group rows by `(size, digest)` and keep groups with more than one member.
4. Report the sum of `size * (copies - 1)` as reclaimable bytes.

The scan is read-only. The tool never deletes, moves, or rewrites your files.

## Options

| Flag | Default | Purpose |
| --- | --- | --- |
| `root` | `.` | File or directory to scan |
| `--min-bytes` | `1` | Skip files smaller than this size |
| `--db` | `:memory:` | SQLite file for the scan index |
| `--json` | off | Print a JSON document instead of text |

## Output format

The JSON mode returns a `summary` object and a `groups` array. Each group includes `size`, `digest`, `copies`, `reclaimable`, and the matching `paths`.

```json
{
  "summary": {"groups": 1, "files": 2, "reclaimable_bytes": 1048576},
  "groups": [
    {
      "size": 1048576,
      "digest": "...",
      "copies": 2,
      "reclaimable": 1048576,
      "paths": ["/home/me/logs/nginx/access.log.1", "/home/me/logs/nginx/access.log.1.copy"]
    }
  ]
}
```

## Project layout

- `dedupe/scanner.py` walks paths and hashes file contents.
- `dedupe/index.py` stores records and builds duplicate groups in SQLite.
- `dedupe/cli.py` parses arguments and formats text or JSON output.
- `tests/test_dedupe.py` covers scanning, grouping, and CLI output.

## Development and tests

```bash
git clone https://github.com/ep-apt/dedupe-reclaim.git
cd dedupe-reclaim
python -m unittest discover -s tests -v
```

The project uses only the Python standard library. `python -m compileall dedupe` checks syntax.

## Limitations and license

Files are compared by size and full SHA-256 digest, not byte-by-byte after a hash match. Permission errors are skipped. The tool is distributed under the MIT license; see `LICENSE`.
