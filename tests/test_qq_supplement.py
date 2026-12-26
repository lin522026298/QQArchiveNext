import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from qq_archive_next.media import capture_media,links
from qq_archive_next.downloads import import_download
from qq_archive_next.supplement import extra

class Supplement(unittest.TestCase):
    def test_invalid_card_and_flat_filename(self):
        self.assertEqual(extra({'content':{'segments':[{'fwd_meta':'{'},None]}}),'')
        self.assertEqual(extra({'msg_type':3,'content':{'filename':'file.txt'}}),'file.txt')

    def test_thumb_is_not_original_and_truncated_object_is_not_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);root=parent/'state';root.mkdir()
            folder=parent/'data'/'Pic'/'Thumb';folder.mkdir(parents=True)
            md5='a'*32
            (folder/(md5+'_720.jpg')).write_bytes(bytes.fromhex('ffd8ff')+b'preview')
            source=dict(media_root=parent/'data',account_key='a',id='one')
            capture_media(root,source)
            segment=dict(media_type='image',primary_md5=md5,thumbnail_md5='',segment_index=0,filename='x')
            with patch('qq_archive_next.media.segments',return_value=[segment]):
                args=[(1,'c2c_messages',{})]
                self.assertIsNone(links(root,'b',args)[1][0].preview)
                item=links(root,'a',args)[1][0]
                self.assertIsNone(item.primary)
                item.preview.path.write_bytes(b'')
                with self.assertRaisesRegex(ValueError,'hash mismatch'):capture_media(root,source)

    def test_verified_import_only(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);root=folder/'state';root.mkdir()
            source=dict(account_key='a',id='one')
            catalog=Mock();catalog.db.execute.return_value=[(1,)]
            data=b'example'
            segment=dict(media_type='attachment',primary_md5=hashlib.md5(data).hexdigest(),thumbnail_md5='',segment_index=0,filename='test.pdf')
            with patch('qq_archive_next.downloads.segments',return_value=[segment]):
                path=folder/'test.pdf';path.write_bytes(b'other')
                args=(root,catalog,source,1,0,folder)
                with self.assertRaisesRegex(ValueError,'MD5 mismatch'):import_download(*args)
                path.write_bytes(data)
                self.assertEqual(import_download(*args)['observations_added'],1)
                self.assertEqual(import_download(*args)['observations_added'],0)
                self.assertEqual(path.read_bytes(),data)
