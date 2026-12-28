"""Local synthetic checks. No browser, microphone, model service or hotkey registration."""
import json
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree
import desk, memory, workflow, chief, rehearse


class Integration(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_restore_all_tables(self):
        path=self.root/'staged.sqlite3'
        with closing(desk.connect(path)) as db:
            chief.setup(db)
            desk.capture(db,'Plan: try synthetic MCP')
            memory.store(db,'Claude','fictional',['automation'],'plan')
            workflow.promote(db,'2026-12-18','synthetic','seconds')
        snapshot=path.read_bytes()
        self.assertEqual(rehearse.rehearse(self.root),dict(notes=1,interests=1,signals=1,opportunities=1))
        self.assertEqual(snapshot,path.read_bytes())
        for name in ('backup','trial'):
            with closing(sqlite3.connect((self.root/'rehearsal'/(name+'.sqlite3')).as_uri()+'?mode=ro',uri=True)) as db:
                self.assertEqual(db.execute('SELECT kind,note FROM notes').fetchone(),('plan','try synthetic MCP'))
                self.assertEqual(db.execute('SELECT topic FROM interests').fetchone(),('automation',))

    def test_export(self):
        rows=[(1,'learned','A & B <test>')]
        a=workflow.report(self.root,'2026-12-18',rows)
        b=workflow.report(self.root,'2026-12-18',rows)
        self.assertNotEqual(a,b)
        with zipfile.ZipFile(a) as z:
            body=''.join(ElementTree.fromstring(z.read('word/document.xml')).itertext())
            self.assertIn('A & B <test>',body)
            self.assertNotIn('MUDDASSIR',body)

    def test_export_private(self):
        with self.assertRaises(ValueError):
            workflow.report(self.root,'2026-12-18',[(1,'note','confidential sample')])
        self.assertEqual(list(self.root.iterdir()),[])

    def test_import(self):
        data=[dict(role='user',content='Explain MCP'),dict(role='assistant',content='Explain RAG'),
              dict(role='user',content='confidential Qwen'),dict(role='user',content='Explain MCP')]
        fixture=self.root/'example.zip'
        with zipfile.ZipFile(fixture,'w') as z:
            z.writestr('conversations.json',json.dumps(data))
        self.assertEqual(list(memory.load(fixture,'ChatGPT',desk.SECRET).values()),[['automation']])

    def test_widget(self):
        import tkinter as tk
        import cockpit
        def walk(parent):
            for child in parent.winfo_children():
                yield child
                yield from walk(child)
        with closing(desk.connect(':memory:')) as db, patch.object(cockpit,'hotkey',lambda queue:None), patch.object(tk.Misc,'focus_force'):
            app=desk.gui(db)
            try:
                app.withdraw()
                for child in app.winfo_children():
                    if isinstance(child,tk.Toplevel):child.withdraw()
                field=next(c for c in walk(app) if isinstance(c,tk.Entry))
                callback=field.bind('<Return>').split('[')[1].split()[0]
                for text in ['Plan: test synthetic record','Plan: test synthetic record','Customer EXAMPLE']:
                    field.delete(0,'end')
                    field.insert(0,text)
                    field.tk.call(callback,*(['0']*19))
                self.assertEqual(db.execute('SELECT kind,note FROM notes').fetchall(),[('plan','test synthetic record')])
                self.assertEqual(field.get(),'Customer EXAMPLE')
                self.assertFalse(db.execute('SELECT * FROM os_reviews').fetchall())
            finally:
                app.destroy()
