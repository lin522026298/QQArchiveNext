"""Rebuildable search projection. Never change a recorded interpretation."""
import base64
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def parts(data):
    content=data.get('content')
    if isinstance(content,str):
        try:content=json.loads(content)
        except ValueError:return
    if not isinstance(content,dict):return
    segments=content.get('segments') or [content]
    if not isinstance(segments,list):return
    for segment in segments:
        if not isinstance(segment,dict):continue
        if data.get('msg_type')==3 and isinstance(segment.get('filename'),str):
            yield segment['filename']
        card=segment.get('fwd_meta') or segment.get('meta')
        if not card:continue
        try:
            if isinstance(card,str):card=json.loads(card)
            if card['app']!='com.tencent.mannounce':continue
            field=card['meta']['mannounce']['text']
            if not isinstance(field,str):continue
            try:text=base64.b64decode(field,validate=True).decode('utf8')
            except ValueError:text=field
            if text:yield text
        except (KeyError,TypeError,ValueError):continue


def extra(data):
    return '\n'.join(dict.fromkeys(t for t in parts(data) if t and t not in (data.get('text') or '')))


def matches(catalog,root,phrase,cancelled=None):
    path=Path(root)/'cache'/'card-search-v2.sqlite'
    if path.is_symlink() or path.parent.is_symlink() or not path.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError('unsafe search cache')
    connection=None
    try:
        path.parent.mkdir(exist_ok=True)
        connection=sqlite3.connect(path,timeout=180)
        connection.execute('BEGIN IMMEDIATE')
    except (OSError,sqlite3.OperationalError) as error:
        if connection:connection.close()
        if isinstance(error,sqlite3.OperationalError) and 'locked' in str(error):raise
        connection=sqlite3.connect(':memory:')
    db=catalog.db
    with closing(connection) as cache:
        cache.execute('CREATE TABLE IF NOT EXISTS checkpoint(v INTEGER PRIMARY KEY,h BLOB)')
        cache.execute('CREATE TABLE IF NOT EXISTS supplement(v INTEGER PRIMARY KEY,t TEXT)')
        if not cache.in_transaction:cache.execute('BEGIN IMMEDIATE')
        last=cache.execute('SELECT * FROM checkpoint').fetchone()
        start=last[0] if last else 0
        if last and not db.execute('SELECT 1 FROM raw_version WHERE id=? AND row_hash=?',last).fetchone():
            cache.execute('DELETE FROM supplement')
            cache.execute('DELETE FROM checkpoint')
            start=0
        end=db.execute('SELECT id,row_hash FROM raw_version ORDER BY id DESC LIMIT 1').fetchone()
        if end and end[0]>start:
            for row in db.execute('SELECT version_id FROM message_version NOT INDEXED WHERE version_id>? AND version_id<=? AND msg_type IN (3,11)',(start,end[0])):
                if cancelled and cancelled():raise InterruptedError('search cancelled')
                text=extra(catalog.normalized(row[0]))
                if text:cache.execute('INSERT INTO supplement VALUES(?,?)',(row[0],text))
            cache.execute('DELETE FROM checkpoint')
            cache.execute('INSERT INTO checkpoint VALUES(?,?)',tuple(end))
        cache.commit()
        return json.dumps(list(map(list,cache.execute('SELECT v,t FROM supplement WHERE instr(lower(t),lower(?))>0',(phrase,)))),ensure_ascii=False)

