"""Read account-bound group titles from a retained QQ group database."""
from __future__ import annotations

import shutil
import sqlite3
import tempfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from .config import inside, key_bytes, load
from .materialize import update

_COMPANION_SIZE_LIMIT = 64 * 1024**2
_GROUP_DATABASE = 'group_info.db'


def _titles(database):
    """Use the list title first and the detail cache for groups absent there."""
    tables = {row[0] for row in database.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    names = {}
    for table in ('group_list', 'group_detail_info_ver1'):
        if table not in tables:
            continue
        columns = {row[1] for row in database.execute('SELECT * FROM pragma_table_info(?)', (table,))}
        if not {'60001', '60007'} <= columns:
            continue
        candidates = defaultdict(set)
        # QQ stores the group number and official title in fields 60001 and 60007.
        for number, title in database.execute(f'SELECT "60001", "60007" FROM {table}'):
            number = str(number).strip()
            if number.isascii() and number.isdecimal() and len(number) <= 20 and isinstance(title, str):
                number = number.lstrip('0')
                title = title.strip()
                if number and title and '\0' not in title:
                    candidates[number].add(title)
        for number, titles in candidates.items():
            if len(titles) == 1:
                names.setdefault(number, next(iter(titles)))
    return names


def _read_copy(root, database, source, cancelled):
    candidates = [database.with_name(database.name + suffix) for suffix in ('', '-wal', '-shm', '-journal')]
    inputs = [inside(root, path.relative_to(root).as_posix()) for path in candidates if path.is_file()]
    if any(path not in candidates for path in inputs):
        return {}
    if sum(path.stat().st_size for path in inputs) > _COMPANION_SIZE_LIMIT:
        return {}

    # The materializer also works with a WAL. Give it a scratch copy so that even
    # lock files stay out of the retained recovery package.
    with tempfile.TemporaryDirectory(prefix='qq-archive-group-titles-') as directory:
        temp = Path(directory)
        original = temp / 'original'
        original.mkdir()
        for path in inputs:
            shutil.copyfile(path, original / path.name)
        decoded = temp / 'view' / 'groups.sqlite'
        update(original / _GROUP_DATABASE, decoded, key_bytes(root, source), cancelled=cancelled)
        with closing(sqlite3.connect(decoded.as_uri() + '?mode=ro&immutable=1', uri=True)) as database:
            return _titles(database)


def archived_group_titles(root, account_key, cancelled):
    """Optional titles from frozen inputs already included in unified backups."""
    try:
        root, config = load(root)
        packages = [package for package in config.get('recovery_packages', ())
                    if package.get('id') == 'current-original-input']
        if len(packages) != 1:
            return {}
        folder = inside(root, packages[0]['root'])
    except (OSError, ValueError, KeyError, TypeError):
        return {}

    combined = defaultdict(set)
    for source in config['sources']:
        if source['account_key'] != account_key:
            continue
        try:
            expected = folder / source['id'] / _GROUP_DATABASE
            database = inside(root, expected.relative_to(root).as_posix())
            if database != expected or not database.is_file():
                continue
            for number, title in _read_copy(root, database, source, cancelled).items():
                combined[number].add(title)
        except InterruptedError:
            raise
        except (OSError, ValueError, KeyError, sqlite3.Error):
            # A missing or unauthenticated optional title source must not prevent
            # reading conversations by their recorded identifiers.
            continue
    return {number: next(iter(titles)) for number, titles in combined.items() if len(titles) == 1}
