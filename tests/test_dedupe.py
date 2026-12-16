'''Tests for scanning, indexing, and CLI output.'''

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from dedupe.cli import main
from dedupe.index import connect, duplicate_groups, init_db, replace_records, summarize
from dedupe.scanner import FileRecord, collect, hash_file


class ScannerTest(unittest.TestCase):
    def test_collect_ignores_small_and_empty_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.bin').write_bytes(b'x' * 32)
            (root / 'b.bin').write_bytes(b'x' * 32)
            (root / 'tiny.txt').write_bytes(b'x')
            (root / 'empty.txt').write_bytes(b'')
            records = collect(root, min_bytes=16)
            self.assertEqual([Path(item.path).name for item in records], ['a.bin', 'b.bin'])
            self.assertEqual(records[0].digest, hash_file(root / 'a.bin'))


class IndexTest(unittest.TestCase):
    def test_duplicate_groups_report_reclaimable(self):
        connection = connect(':memory:')
        self.addCleanup(connection.close)
        init_db(connection)
        records = [
            FileRecord('/logs/a.log', 16, 'abc'),
            FileRecord('/logs/b.log', 16, 'abc'),
            FileRecord('/logs/c.log', 16, 'def'),
        ]
        replace_records(connection, records)
        groups = duplicate_groups(connection, min_bytes=1)
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]['copies'], 2)
        self.assertEqual(groups[0]['reclaimable'], 16)
        self.assertEqual(summarize(groups)['reclaimable_bytes'], 16)


class CliTest(unittest.TestCase):
    def test_cli_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'one.log').write_bytes(b'x' * 16)
            (root / 'two.log').write_bytes(b'x' * 16)
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(root), '--min-bytes', '8', '--json'])
            self.assertEqual(code, 0)
            payload = json.loads(output.getvalue())
            self.assertEqual(payload['summary']['groups'], 1)
            self.assertEqual(payload['summary']['files'], 2)
            self.assertEqual(payload['summary']['reclaimable_bytes'], 16)
            self.assertEqual(len(payload['groups'][0]['paths']), 2)
