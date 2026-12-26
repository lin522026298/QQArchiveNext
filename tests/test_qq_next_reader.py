import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
import uuid
from contextlib import closing
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'viewer/qq_nt_archive_viewer/src'))
from qq_archive_next.catalog import Catalog
from qq_archive_next.reader import NextArchiveStore
from qq_next_fixture import PASSWORD,native,wrap
from test_qq_next_catalog import fixture


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.input=self.root/'input.sqlite';fixture(self.input)
        db=sqlite3.connect(self.input)
        db.executemany('INSERT INTO c2c_messages SELECT ?,?,direction,sender_uid,sender_qq,peer_uid,peer_qq,msg_type,content_type,proto_ver,inner_ts,?,content FROM c2c_messages WHERE msg_id=1',
          [(n,100+n,('A_研究%计划 TEST' if n%2 else '研究新计划 Test')) for n in range(2,412)])
        db.commit();db.close()
        self.catalog=Catalog(self.root/'catalog.sqlite')
        self.args=dict(source_id='source',account_key='account',binding='fixed',kind='publication')
        self.catalog.import_sqlite(self.input,**self.args)
        self.manifest=self.root/'viewer-account.json'
        self.manifest.write_text(json.dumps({'schema':'qq-next-viewer/1','account_key':'account','catalog':'catalog.sqlite'}),encoding='utf-8')
        self.reader=NextArchiveStore(self.manifest)

    def tearDown(self):self.reader.close();self.catalog.close();self.temp.cleanup()

    def test_replay_search_paging_and_context(self):
        conversation=self.reader.conversations()[0]
        latest=self.reader.latest_messages(conversation)
        self.assertEqual(len(latest),200)
        older=self.reader.older_messages(conversation,latest[0]);self.assertEqual(len(older),200)
        self.assertFalse({m.msg_id for m in latest}&{m.msg_id for m in older})
        self.assertEqual(len(self.reader.search('研究',limit=1000)),411)
        self.assertEqual(len(self.reader.search('研究新',limit=1000)),205)
        self.assertEqual(len(self.reader.search('_研究%',limit=1000)),205)
        self.assertEqual(len(self.reader.search('test',limit=1000)),410)
        hits=self.reader.search('test',limit=201)
        next_hits=self.reader.search('test',limit=201,offset=200)
        self.assertEqual(hits[200].msg_id,next_hits[0].msg_id)
        located=self.reader.messages_around(conversation,hits[0].msg_id)
        self.assertIn(hits[0].msg_id,[m.msg_id for m in located])
        self.assertEqual(self.reader.observations(hits[0].msg_id)[0]['source_id'],'source')
        self.catalog.verify()

    def test_supplement_incremental_revert_and_scoped_page(self):
        import base64
        text='公告正文选课'
        meta={'app':'com.tencent.mannounce','meta':{'mannounce':{'text':base64.b64encode(text.encode()).decode()}}}
        card=json.dumps({'segments':[{'fwd_meta':json.dumps(meta)}]})
        def change(value,kind):
            with closing(sqlite3.connect(self.input)) as db:
                db.execute("UPDATE c2c_messages SET text=NULL,msg_type=?,content=?,peer_qq=789,peer_uid='other' WHERE msg_id=1",(kind,value))
                db.commit()
            self.catalog.import_sqlite(self.input,**self.args)
        self.assertFalse(self.reader.search(text))
        change(card,11)
        conv=self.reader.conversations('789')[0]
        hit=self.reader.search(text,conversation=conv)[0]
        self.assertEqual(self.reader.latest_messages(conv)[0].text,text)
        self.assertFalse(self.reader.search(text,conversation=self.reader.conversations('456')[0]))
        self.assertFalse(self.reader.messages_around(self.reader.conversations('456')[0],hit.msg_id))
        change(json.dumps({'filename':'研究新计划.pdf'}),3)
        self.assertFalse(self.reader.search(text))
        self.assertEqual(len(self.reader.search('研究新',conversation=conv,limit=1)),1)
        self.assertFalse(self.reader.search('研究新',conversation=conv,limit=1,offset=1))
        change(card,11)
        self.assertEqual(self.reader.search(text)[0].msg_id,hit.msg_id)
        self.catalog.verify()

    def test_group_name_and_number_open_same_account_conversation(self):
        with closing(sqlite3.connect(self.input)) as db:
            db.execute('''CREATE TABLE group_messages(
                msg_id INTEGER PRIMARY KEY,timestamp INTEGER,direction INTEGER,
                sender_uid TEXT,sender_qq INTEGER,group_id TEXT,group_qq INTEGER,
                msg_type INTEGER,content_type INTEGER,proto_ver TEXT,inner_ts INTEGER,
                text TEXT,content TEXT)''')
            db.execute('INSERT INTO group_messages VALUES(1,100,0,\'sender\',123,\'uid\',456,1,1,NULL,NULL,\'sample\',\'{}\')')
            db.commit()
        self.catalog.import_sqlite(self.input,**self.args)
        state_id=str(uuid.uuid4())
        (self.root/'OWNER.json').write_text(json.dumps({'schema':'qq-next-state/1','id':state_id}),encoding='utf-8')
        (self.root/'private').mkdir()
        (self.root/'private/source.key').write_bytes(PASSWORD)
        recovery=self.root/'recovery/current'
        sources=[]
        for account,title in (('account','本账号测试群'),('other','其他账号测试群')):
            archive=recovery/account
            archive.mkdir(parents=True)
            source=self.root/(account+'.sqlite')
            native(source)
            with closing(sqlite3.connect(source)) as db:
                db.execute('CREATE TABLE group_list("60001" INTEGER,"60007" TEXT)')
                db.execute('INSERT INTO group_list VALUES (?,?)',(456,title))
                db.commit()
            wrap(source,archive/'group_info.db')
            sources.append({'id':account,'account_key':account,
                'database':str(self.root.parent/'unused-fixture-source'/'nt_msg.db'),
                'key_file':'private/source.key'})
        config={'schema':'qq-next-config/2','state_id':state_id,'sources':sources,
            'recovery_packages':[{'id':'current-original-input','root':'recovery/current',
                                  'inventory':'recovery/current_inventory.jsonl'}]}
        (self.root/'config.private.json').write_text(json.dumps(config),encoding='utf-8')
        by_name=self.reader.conversations('本账号测试群','群聊')
        self.assertEqual(len(by_name),1)
        self.assertEqual(by_name,self.reader.conversations('456','群聊'))
        self.assertEqual(self.reader.conversations('其他账号测试群','群聊'),[])
        self.assertEqual([message.text for message in self.reader.latest_messages(by_name[0])],['sample'])

    def test_live_summary_reloads_after_old_message_edit_and_backfill(self):
        first,overview,conversations=self.reader.summaries();self.assertEqual(overview['c2c_messages'],411)
        db=sqlite3.connect(self.input)
        db.execute("UPDATE c2c_messages SET text='修订版本' WHERE msg_id=1")
        db.execute('INSERT INTO c2c_messages SELECT -99,1,direction,sender_uid,sender_qq,peer_uid,peer_qq,msg_type,content_type,proto_ver,inner_ts,\'回填\',content FROM c2c_messages WHERE msg_id=1')
        db.commit();db.close();self.catalog.import_sqlite(self.input,**self.args)
        second,overview,conversations=self.reader.summaries()
        self.assertGreater(second,first);self.assertEqual(overview['c2c_messages'],412)
        self.assertEqual(conversations[0].message_count,412)
        hit=self.reader.search('修订',limit=10)[0]
        self.assertEqual(len(self.reader.observations(hit.msg_id)),2)

    def test_async_window_load_and_close_during_search(self):
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from qq_nt_archive_viewer.app import MainWindow,create_application
        application=create_application();window=MainWindow(self.manifest,'account',settings_app='QQArchiveNextTests')
        deadline=time.monotonic()+10
        while window._reads and time.monotonic()<deadline:application.processEvents();time.sleep(.002)
        self.assertEqual(window.conversations.count(),1)
        window.select_conversation(window.store._conversation_cache[0])
        while window._reads and time.monotonic()<deadline:application.processEvents();time.sleep(.002)
        self.assertEqual(len(window.current_messages),200)
        window.global_search.setText('研究');window.search();window.close()
        while window._pool.activeThreadCount() and time.monotonic()<deadline:application.processEvents();time.sleep(.002)
        window.close()
        application.processEvents();self.assertEqual(window._pool.activeThreadCount(),0)

    def test_unknown_timestamp_records_remain_reachable_through_every_page(self):
        db=sqlite3.connect(self.input);db.execute('UPDATE c2c_messages SET timestamp=NULL WHERE msg_id IN (1,2,3)');db.commit();db.close()
        self.catalog.import_sqlite(self.input,**self.args)
        conversation=self.reader.conversations()[0];page=self.reader.latest_messages(conversation);all_messages=list(page)
        while page:
            page=self.reader.older_messages(conversation,page[0]);all_messages=page+all_messages
        self.assertEqual(len(all_messages),411);self.assertEqual(len({m.msg_id for m in all_messages}),411)
        unknown=[m for m in all_messages if m.timestamp is None];self.assertEqual(len(unknown),3)
        self.assertTrue(self.reader.newer_messages(conversation,unknown[-1]))
        self.assertIn(unknown[0].msg_id,[m.msg_id for m in self.reader.messages_around(conversation,unknown[0].msg_id)])
        os.environ['QT_QPA_PLATFORM']='offscreen'
        from qq_nt_archive_viewer.app import MainWindow,create_application
        application=create_application();window=MainWindow(self.manifest,'account',settings_app='QQArchiveNextTests')
        deadline=time.monotonic()+5
        while window._reads and time.monotonic()<deadline:application.processEvents();time.sleep(.002)
        window.current_conversation=conversation;window.current_messages=unknown;window.current_media={}
        window.render_page('未知时间',media_ready=True)
        self.assertTrue(window.older.isEnabled());self.assertTrue(window.newer.isEnabled())
        window.close();application.processEvents()

