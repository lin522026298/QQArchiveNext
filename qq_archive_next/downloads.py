"""Explicit, offline supplement for a selected QQ message. Caller holds WriterLock."""
from pathlib import Path
import shutil
import tempfile

from .media import capture_media,hash_file,segments


def import_download(root,catalog,source,published_id,segment_index,folder):
    folder=Path(folder)
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError('invalid local download directory')
    rows=catalog.db.execute('''SELECT version_id FROM message_head
        WHERE published_id=? AND account_key=? AND source_id=?''',
        (published_id,source['account_key'],source['id']))
    files=[s for row in rows for s in segments(catalog.native_fields(row[0]))
           if s['media_type']=='attachment' and s['segment_index']==segment_index]
    if len(files)!=1:raise ValueError('no unique native attachment')
    name=files[0]['filename'];expected=files[0]['primary_md5']
    if (not name or name in ('.','..') or any(c in name for c in '/\\:') or
        Path(name).is_reserved() or len(expected)!=32):raise ValueError('unsafe or incomplete metadata')
    path=folder/name
    if path.is_symlink() or not path.is_file() or path.resolve().parent!=folder.resolve():
        raise ValueError('missing or linked download')
    with tempfile.TemporaryDirectory(dir=root,prefix='.qq-download-') as tmp:
        dest=Path(tmp)/'File'/'verified-downloads'/expected/name
        dest.parent.mkdir(parents=True)
        shutil.copyfile(path,dest)
        if hash_file(dest)[2]!=expected:raise ValueError('download MD5 mismatch')
        return capture_media(root,dict(source,media_root=tmp),full=True)

