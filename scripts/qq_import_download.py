"""Offline import of one known message attachment; exit the archive app first."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from qq_archive_next.catalog import Catalog
from qq_archive_next.config import load
from qq_archive_next.downloads import import_download
from qq_archive_next.guard import WriterLock

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state',type=Path,required=True)
    p.add_argument('--source',required=True)
    p.add_argument('--message',type=int,required=True)
    p.add_argument('--segment',type=int,required=True)
    p.add_argument('--folder',type=Path,required=True)
    args=p.parse_args()
    root=args.state.resolve(strict=True)
    with WriterLock(root):
        source=next(s for s in load(root)[1]['sources'] if s['id']==args.source)
        catalog=Catalog(root/'catalog.sqlite',readonly=True)
        try:print(import_download(root,catalog,source,args.message,args.segment,args.folder))
        finally:catalog.close()
