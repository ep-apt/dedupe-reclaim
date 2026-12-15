'''SQLite index for duplicate file groups.'''

from __future__ import annotations

import sqlite3
from pathlib import Path

from .scanner import FileRecord

SCHEMA = '''
CREATE TABLE IF NOT EXISTS files (
    path TEXT PRIMARY KEY,
    size INTEGER NOT NULL,
    digest TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS files_size_digest ON files(size, digest);
'''


def connect(db_path: str | Path) -> sqlite3.Connection:
    '''Open a connection with row access by column name.'''
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def init_db(connection: sqlite3.Connection) -> None:
    '''Create the index table and lookup index.'''
    connection.executescript(SCHEMA)
    connection.commit()


def replace_records(connection: sqlite3.Connection, records: list[FileRecord]) -> None:
    '''Replace the current scan with records.'''
    connection.execute('DELETE FROM files')
    connection.executemany(
        'INSERT INTO files(path, size, digest) VALUES (?, ?, ?)',
        [(record.path, record.size, record.digest) for record in records],
    )
    connection.commit()


def duplicate_groups(connection: sqlite3.Connection, min_bytes: int = 0) -> list[dict]:
    '''Return groups that share both size and digest.'''
    rows = connection.execute(
        '''
        SELECT size, digest, COUNT(*) AS copies
        FROM files
        WHERE size >= ?
        GROUP BY size, digest
        HAVING COUNT(*) > 1
        ORDER BY size DESC, digest
        ''',
        (min_bytes,),
    ).fetchall()
    groups = []
    for row in rows:
        paths = [
            item['path']
            for item in connection.execute(
                'SELECT path FROM files WHERE size = ? AND digest = ? ORDER BY path',
                (row['size'], row['digest']),
            )
        ]
        groups.append(
            {
                'size': row['size'],
                'digest': row['digest'],
                'copies': row['copies'],
                'reclaimable': row['size'] * (row['copies'] - 1),
                'paths': paths,
            }
        )
    return groups


def summarize(groups: list[dict]) -> dict:
    '''Return counts and total reclaimable bytes for groups.'''
    return {
        'groups': len(groups),
        'files': sum(group['copies'] for group in groups),
        'reclaimable_bytes': sum(group['reclaimable'] for group in groups),
    }
