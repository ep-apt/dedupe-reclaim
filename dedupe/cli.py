'''Command line interface for the duplicate file finder.'''

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .index import connect, duplicate_groups, init_db, replace_records, summarize
from .scanner import collect


def build_parser() -> argparse.ArgumentParser:
    '''Build the argument parser.'''
    parser = argparse.ArgumentParser(
        prog='dedupe',
        description='Find duplicate files and report reclaimable bytes.',
    )
    parser.add_argument('root', nargs='?', default='.', help='file or directory to scan')
    parser.add_argument('--min-bytes', type=int, default=1, help='skip files smaller than this size')
    parser.add_argument('--db', default=':memory:', help='sqlite file for the scan index')
    parser.add_argument('--json', action='store_true', help='print a JSON document')
    return parser


def run(args: argparse.Namespace) -> int:
    '''Scan the requested path and print duplicate groups.'''
    root = Path(args.root).expanduser()
    if not root.exists():
        raise SystemExit(f'path not found: {root}')
    if args.min_bytes < 0:
        raise SystemExit('--min-bytes must be zero or greater')

    records = collect(root, args.min_bytes)
    connection = connect(args.db)
    try:
        init_db(connection)
        replace_records(connection, records)
        groups = duplicate_groups(connection, args.min_bytes)
        summary = summarize(groups)
        if args.json:
            payload = {'summary': summary, 'groups': groups}
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(f'Scanned {len(records)} files')
            for group in groups:
                print(f"{group['copies']} copies x {group['size']} bytes  reclaim {group['reclaimable']} bytes")
                for path in group['paths']:
                    print(f'  {path}')
            print(f"Reclaimable: {summary['reclaimable_bytes']} bytes across {summary['groups']} groups")
    finally:
        connection.close()
    return 0


def main(argv: list[str] | None = None) -> int:
    '''Parse arguments and run the scan.'''
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
