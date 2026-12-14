'''Walk a directory tree and fingerprint candidate files.'''

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True)
class FileRecord:
    '''A file path, its size, and its SHA-256 digest.'''

    path: str
    size: int
    digest: str


def iter_files(root: Path) -> Iterable[Path]:
    '''Yield regular files under root in deterministic order.'''
    if root.is_file():
        yield root
        return
    for current, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if not name.startswith('.'))
        for name in sorted(filenames):
            candidate = Path(current) / name
            if candidate.is_symlink() or not candidate.is_file():
                continue
            yield candidate


def hash_file(path: Path) -> str:
    '''Return the hexadecimal SHA-256 digest for path.'''
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def collect(root: Path, min_bytes: int = 0) -> list[FileRecord]:
    '''Collect non-empty files at or above min_bytes.'''
    records: list[FileRecord] = []
    for path in iter_files(root):
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size < min_bytes or size == 0:
            continue
        try:
            digest = hash_file(path)
        except OSError:
            continue
        records.append(FileRecord(str(path), size, digest))
    return records
